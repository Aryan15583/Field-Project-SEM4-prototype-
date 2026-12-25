"""Daily quests: three small goals a day. Finishing all three pays a bonus.

Every learner gets the XP quest plus two others, picked from the pool with a seed made from their id and the
date, so the choice is stable all day and differs between learners and days. Progress is only ever counted
server-side, from the same events that award XP, so it can't be faked from the browser.
"""
import random
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import DailyQuest, User
from . import gamification

BONUS_XP = 15

# key -> (title, target). "{n}" is replaced by the target. The XP target follows the learner's daily goal.
POOL: dict[str, tuple[str, int]] = {
    "lessons": ("Finish {n} lessons", 2),
    "perfect": ("Finish a lesson with no mistakes", 1),
    "practice": ("Finish a practice round", 1),
    "correct": ("Answer {n} questions correctly", 15),
    "daily": ("Solve today's daily challenge", 1),
}


def _xp_target(user: User) -> int:
    return max(10, min(50, user.daily_goal or 30))


def _title(key: str, target: int) -> str:
    template = "Earn {n} XP" if key == "xp" else POOL[key][0]
    return template.format(n=target)


def _pick(user: User, day: date) -> list[tuple[str, int]]:
    rng = random.Random(f"{user.id}:{day.isoformat()}")
    others = rng.sample(sorted(POOL), 2)
    return [("xp", _xp_target(user))] + [(k, POOL[k][1]) for k in others]


def ensure(db: Session, user: User, day: date | None = None) -> list[DailyQuest]:
    """Today's three quests, created on first use."""
    day = day or gamification.today()
    rows = list(db.scalars(select(DailyQuest).where(DailyQuest.user_id == user.id, DailyQuest.day == day).order_by(DailyQuest.id)))
    if rows:
        return rows
    try:
        with db.begin_nested():  # two requests at once: the unique (user, day, key) constraint lets only one create them
            rows = [DailyQuest(user_id=user.id, day=day, key=k, target=t, progress=0) for k, t in _pick(user, day)]
            db.add_all(rows)
    except IntegrityError:
        rows = list(db.scalars(select(DailyQuest).where(DailyQuest.user_id == user.id, DailyQuest.day == day).order_by(DailyQuest.id)))
    return rows


def progress(db: Session, user: User, key: str, amount: int = 1) -> list[str]:
    """Count an event towards today's quest of that kind. Returns the quests it completed."""
    if amount <= 0 or gamification.debug_active(user):
        return []
    rows = ensure(db, user)
    done: list[str] = []
    for q in rows:
        if q.key == key and q.completed_at is None:
            q.progress = min(q.target, q.progress + amount)
            if q.progress >= q.target:
                q.completed_at = datetime.now(timezone.utc)
                done.append(key)
    day = gamification.today()
    if done and all(q.completed_at for q in rows) and user.quest_bonus_on != day:
        user.quest_bonus_on = day
        gamification.award_xp(db, user, BONUS_XP, "quests")
    return done


def public(db: Session, user: User) -> dict:
    day = gamification.today()
    if gamification.debug_active(user):  # debug mode: today's quests shown done, nothing is saved
        return {
            "day": day.isoformat(),
            "quests": [{"key": k, "title": _title(k, t), "target": t, "progress": t, "done": True} for k, t in _pick(user, day)],
            "bonus_xp": BONUS_XP,
            "bonus_earned": True,
            "streak_freezes": gamification.MAX_FREEZES,
            "max_freezes": gamification.MAX_FREEZES,
            "debug": True,
        }
    rows = ensure(db, user)
    return {
        "day": day.isoformat(),
        "quests": [
            {"key": q.key, "title": _title(q.key, q.target), "target": q.target, "progress": q.progress, "done": q.completed_at is not None}
            for q in rows
        ],
        "bonus_xp": BONUS_XP,
        "bonus_earned": user.quest_bonus_on == day,
        "streak_freezes": user.streak_freezes or 0,
        "max_freezes": gamification.MAX_FREEZES,
    }
