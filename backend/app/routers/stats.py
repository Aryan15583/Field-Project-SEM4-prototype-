"""Dashboard statistics, leaderboard and profile settings."""
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Course, Lesson, LessonAttempt, Unit, User, UserLesson, XpEvent
from ..schemas import me_out
from ..services import leagues, quests
from ..security.deps import get_current_user
from ..services import gamification, social

router = APIRouter(prefix="/api", tags=["stats"])

CurrentUser = Annotated[User, Depends(get_current_user)]
DB = Annotated[Session, Depends(get_db)]


@router.get("/stats")
def stats(user: CurrentUser, db: DB):
    today = gamification.today()
    start = today - timedelta(days=13)
    events = db.execute(
        select(XpEvent.amount, XpEvent.created_at).where(
            XpEvent.user_id == user.id,
            XpEvent.created_at >= datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc),
        )
    ).all()
    per_day = {start + timedelta(days=i): 0 for i in range(14)}
    for amount, created in events:
        d = gamification.aware(created).date()
        if d in per_day:
            per_day[d] += amount

    per_course = db.execute(
        select(Course.title, func.count(UserLesson.id))
        .select_from(UserLesson)
        .join(Lesson, Lesson.id == UserLesson.lesson_id)
        .join(Unit, Unit.id == Lesson.unit_id)
        .join(Course, Course.id == Unit.course_id)
        .where(UserLesson.user_id == user.id, UserLesson.completed_count > 0)
        .group_by(Course.title)
    ).all()
    earned = {b.badge: b.earned_at for b in user.badges}
    if gamification.debug_active(user):  # debug mode: every achievement shown as earned (nothing is saved)
        now = datetime.now(timezone.utc)
        earned = {k: earned.get(k, now) for k in gamification.BADGES}
    return {
        "xp_by_day": [{"day": d.strftime("%b %d"), "xp": xp} for d, xp in per_day.items()],
        "lessons_by_course": [{"course": title, "lessons": n} for title, n in per_course],
        "badges": [
            {"key": k, **meta, "earned": k in earned, "earned_at": earned[k].isoformat() if k in earned else None}
            for k, meta in gamification.BADGES.items()
        ],
        "lessons_completed": sum(n for _, n in per_course),
    }


@router.get("/recap")
def weekly_recap(user: CurrentUser, db: DB):
    """The last 7 days (today included) next to the 7 before: XP, lessons, accuracy, active days and best day."""
    today = gamification.today()
    start = today - timedelta(days=13)
    since = datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc)
    week_from = today - timedelta(days=6)
    per_day = {start + timedelta(days=i): 0 for i in range(14)}
    for amount, created in db.execute(select(XpEvent.amount, XpEvent.created_at).where(XpEvent.user_id == user.id, XpEvent.created_at >= since)):
        d = gamification.aware(created).date()
        if d in per_day:
            per_day[d] += amount
    this_week = {d: xp for d, xp in per_day.items() if d >= week_from}
    last_week_xp = sum(xp for d, xp in per_day.items() if d < week_from)
    week_since = datetime.combine(week_from, datetime.min.time(), tzinfo=timezone.utc)
    lessons = db.execute(
        select(LessonAttempt.correct_ids, LessonAttempt.mistakes).where(
            LessonAttempt.user_id == user.id, LessonAttempt.completed_at.is_not(None), LessonAttempt.completed_at >= week_since
        )
    ).all()
    right = sum(len(ids or []) for ids, _ in lessons)
    wrong = sum(m or 0 for _, m in lessons)
    best_day, best_xp = max(this_week.items(), key=lambda kv: (kv[1], kv[0]))
    tier = leagues.TIERS[min(max(user.league_tier or 0, 0), leagues.TOP)]
    return {
        "from": week_from.isoformat(),
        "to": today.isoformat(),
        "xp": sum(this_week.values()),
        "xp_last_week": last_week_xp,
        "lessons": len(lessons),
        "accuracy": round(100 * right / (right + wrong)) if right + wrong else None,
        "active_days": sum(1 for xp in this_week.values() if xp > 0),
        "best_day": {"date": best_day.isoformat(), "xp": best_xp} if best_xp else None,
        "streak": gamification.current_streak(user),
        "league": tier,
    }


@router.get("/quests")
def daily_quests(user: CurrentUser, db: DB):
    """Today's three quests, the all-done bonus, and the learner's streak freezes."""
    data = quests.public(db, user)
    db.commit()  # (the first call of the day creates the quests)
    return data


@router.get("/leaderboard")
def leaderboard(user: CurrentUser, db: DB, scope: Literal["league", "global", "friends"] = "global"):
    """Weekly XP rankings: your tier's league race, everyone, or just you and the people you follow."""
    week = social.week_start().date().isoformat()
    if leagues.settle_due(db):  # (first look at leagues in a new week: last week's promotions happen now)
        db.commit()
    if scope == "league":
        data = leagues.board(db, user)
        db.commit()
        return {"week_start": week, "scope": scope, **data}
    return {"week_start": week, "scope": scope, "entries": social.league(db, user, scope)}


class ProfileIn(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=60, pattern=r"^[^<>]*$")
    daily_goal: int | None = Field(None, ge=10, le=200)
    reminder_emails: bool | None = None


@router.patch("/profile")
def update_profile(body: ProfileIn, user: CurrentUser, db: DB):
    if body.name is not None:
        user.name = body.name.strip()
    if body.daily_goal is not None:
        user.daily_goal = body.daily_goal
    if body.reminder_emails is not None:
        user.reminder_emails = body.reminder_emails
    db.commit()
    return me_out(db, user)
