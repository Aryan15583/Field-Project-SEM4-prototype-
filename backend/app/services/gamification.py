"""XP, streaks, hearts and badges. All awarding happens server-side only."""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Course, Lesson, Unit, User, UserBadge, UserLesson, XpEvent
from ..security.tokens import aware

BADGES: dict[str, dict] = {
    "first_lesson": {"name": "Hello, World!", "icon": "👋", "desc": "Complete your first lesson"},
    "perfect": {"name": "Flawless", "icon": "💎", "desc": "Finish a lesson without mistakes"},
    "streak_3": {"name": "On Fire", "icon": "🔥", "desc": "Reach a 3-day streak"},
    "streak_7": {"name": "Week Warrior", "icon": "⚡", "desc": "Reach a 7-day streak"},
    "xp_100": {"name": "Centurion", "icon": "💯", "desc": "Earn 100 XP"},
    "xp_500": {"name": "XP Hoarder", "icon": "🏆", "desc": "Earn 500 XP"},
    "polyglot": {"name": "Polyglot", "icon": "🌐", "desc": "Complete lessons in 3 languages"},
    "daily": {"name": "Challenger", "icon": "🎯", "desc": "Solve a daily challenge"},
    "checkpoint": {"name": "Checkpoint", "icon": "🏁", "desc": "Pass a chapter test"},
    "jumper": {"name": "Fast Track", "icon": "🚀", "desc": "Pass a readiness test to jump ahead"},
    "practice": {"name": "Sharpened", "icon": "🧠", "desc": "Finish a practice session"},
    "friend": {"name": "Friendly", "icon": "🤝", "desc": "Follow a friend"},
    "contender": {"name": "Contender", "icon": "⏱️", "desc": "Finish a weekly contest"},
    "podium": {"name": "Podium", "icon": "🥇", "desc": "Finish a weekly contest in the top 3"},
}


MAX_FREEZES = 2
FREEZE_EVERY = 7  # a new streak freeze for every 7 days of streak (up to MAX_FREEZES)


def today() -> date:
    return datetime.now(timezone.utc).date()


def debug_active(user: User) -> bool:
    """Admin debug mode: unlimited hearts, everything unlocked, and nothing is saved (XP, streaks, progress)."""
    return user.role == "admin" and bool(user.debug_mode)


def refill_hearts(user: User) -> None:
    s = get_settings()
    if debug_active(user):
        user.hearts = s.max_hearts
        user.hearts_updated_at = datetime.now(timezone.utc)
        return
    if user.hearts >= s.max_hearts:
        return  # (nothing to refill - and no needless database write; lose_heart() restarts the clock)
    elapsed = datetime.now(timezone.utc) - aware(user.hearts_updated_at)
    gained = int(elapsed.total_seconds() // (s.heart_refill_minutes * 60))
    if gained > 0:
        user.hearts = min(s.max_hearts, user.hearts + gained)
        user.hearts_updated_at = aware(user.hearts_updated_at) + timedelta(minutes=gained * s.heart_refill_minutes)


def lose_heart(user: User) -> None:
    if debug_active(user):
        return
    refill_hearts(user)
    if user.hearts >= get_settings().max_hearts:
        user.hearts_updated_at = datetime.now(timezone.utc)
    user.hearts = max(0, user.hearts - 1)


def _missed_days(user: User, d: date) -> int:
    """Whole days with no activity between the last active day and d (0 if active yesterday or today)."""
    if user.last_active_date is None:
        return 0
    return max(0, (d - user.last_active_date).days - 1)


def current_streak(user: User) -> int:
    """The streak as the learner sees it. Missed days that their streak freezes can still cover keep it alive;
    the freezes are only spent when they next earn XP (see award_xp)."""
    if user.last_active_date is None:
        return 0
    missed = _missed_days(user, today())
    if missed and missed > (user.streak_freezes or 0):
        return 0
    return user.streak_current


def award_xp(db: Session, user: User, amount: int, reason: str) -> None:
    if amount <= 0 or debug_active(user):
        return  # (debug mode never changes real XP or streaks)
    db.add(XpEvent(user_id=user.id, amount=amount, reason=reason))
    user.xp_total += amount
    d = today()
    if user.last_active_date != d:
        missed = _missed_days(user, d)
        if user.last_active_date is None:
            user.streak_current = 1
        elif missed == 0:
            user.streak_current += 1
        elif missed <= (user.streak_freezes or 0):
            # streak freezes cover the missed days: spend one per day and carry on
            user.streak_freezes -= missed
            user.last_freeze_used_on = d
            user.streak_current += 1
        else:
            user.streak_current = 1
        user.last_active_date = d
        if user.streak_current % FREEZE_EVERY == 0 and (user.streak_freezes or 0) < MAX_FREEZES:
            user.streak_freezes = (user.streak_freezes or 0) + 1
    user.streak_best = max(user.streak_best, user.streak_current)
    if reason != "quests":  # (the quests bonus itself must not count towards the XP quest)
        from . import quests

        quests.progress(db, user, "xp", amount)


def grant_badge(db: Session, user: User, key: str, earned: list[str]) -> None:
    if not db.scalar(select(UserBadge.id).where(UserBadge.user_id == user.id, UserBadge.badge == key)):
        db.add(UserBadge(user_id=user.id, badge=key))
        earned.append(key)


def check_badges(
    db: Session, user: User, *, perfect: bool = False, daily: bool = False, test: str | None = None, practice: bool = False
) -> list[str]:
    earned: list[str] = []
    db.flush()
    # lessons actually played (rows from testing out have completed_count 0)
    played = (UserLesson.user_id == user.id) & (UserLesson.completed_count > 0)
    lessons_done = db.scalar(select(func.count()).select_from(UserLesson).where(played)) or 0
    if lessons_done >= 1:
        grant_badge(db, user, "first_lesson", earned)
    if perfect:
        grant_badge(db, user, "perfect", earned)
    if daily:
        grant_badge(db, user, "daily", earned)
    if test == "unit":
        grant_badge(db, user, "checkpoint", earned)
    if test == "section":
        grant_badge(db, user, "jumper", earned)
    if practice:
        grant_badge(db, user, "practice", earned)
    if user.streak_current >= 3:
        grant_badge(db, user, "streak_3", earned)
    if user.streak_current >= 7:
        grant_badge(db, user, "streak_7", earned)
    if user.xp_total >= 100:
        grant_badge(db, user, "xp_100", earned)
    if user.xp_total >= 500:
        grant_badge(db, user, "xp_500", earned)
    languages = db.scalar(
        select(func.count(func.distinct(Course.id)))
        .select_from(UserLesson)
        .join(Lesson, Lesson.id == UserLesson.lesson_id)
        .join(Unit, Unit.id == Lesson.unit_id)
        .join(Course, Course.id == Unit.course_id)
        .where(played)
    ) or 0
    if languages >= 3:
        grant_badge(db, user, "polyglot", earned)
    return earned


def xp_today(db: Session, user: User) -> int:
    start = datetime.combine(today(), datetime.min.time(), tzinfo=timezone.utc)
    return db.scalar(select(func.coalesce(func.sum(XpEvent.amount), 0)).where(XpEvent.user_id == user.id, XpEvent.created_at >= start)) or 0
