from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import Contest, ContestEntry, Exercise, LessonAttempt, TestAttempt, User
from ..security.deps import get_current_user
from ..security.ratelimit import check
from ..services import ai_tutor, catalog

router = APIRouter(prefix="/api/ai", tags=["ai"])


class HintIn(BaseModel):
    exercise_id: int
    attempt: str | None = Field(None, max_length=2000)
    level: int = Field(1, ge=1, le=3)  # 1 = a nudge, 2 = narrows it down, 3 = nearly the answer
    attempt_id: str | None = Field(None, max_length=32)  # the lesson being played: level 3 there costs the perfect bonus


@router.post("/hint")
async def get_hint(body: HintIn, user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    # Per-user hourly budget: protects the paid AI API from abuse / cost-exhaustion attacks.
    allowed, retry = check(f"ai:u{user.id}", get_settings().rate_limit_ai_per_hour, 3600)
    if not allowed:
        raise HTTPException(429, "Hint limit reached for this hour. Try solving it on your own!", headers={"Retry-After": str(retry)})
    ex = catalog.exercise(db, body.exercise_id)
    if ex is None:
        raise HTTPException(404, "Exercise not found")
    if _in_open_test(db, user, ex.id):
        raise HTTPException(403, "Hints aren't available during a test or contest - you've got this!")
    cost = ""
    if body.level >= 3 and body.attempt_id:
        lesson_attempt = db.get(LessonAttempt, body.attempt_id)
        if lesson_attempt and lesson_attempt.user_id == user.id and lesson_attempt.completed_at is None and lesson_attempt.lesson_id == ex.lesson_id:
            if ex.id not in (lesson_attempt.hinted or []):
                lesson_attempt.hinted = [*(lesson_attempt.hinted or []), ex.id]
                db.commit()
            cost = "perfect"
    text, source, more = await ai_tutor.hint(ex, body.attempt, body.level)
    return {"hint": text, "source": source, "level": body.level, "more": more and body.level < 3, "cost": cost}


@router.get("/status")
def status(user: Annotated[User, Depends(get_current_user)]):
    return {"ai_enabled": ai_tutor.configured()}


def _in_open_test(db: Session, user: User, exercise_id: int) -> bool:
    since = datetime.now(timezone.utc) - timedelta(hours=2)  # test attempts expire after 2 hours
    open_tests = db.scalars(
        select(TestAttempt.exercise_ids).where(
            TestAttempt.user_id == user.id, TestAttempt.completed_at.is_(None), TestAttempt.started_at >= since
        )
    )
    if any(exercise_id in ids for ids in open_tests):
        return True
    # a contest run that is still in progress
    open_runs = db.scalars(
        select(Contest.exercise_ids)
        .join(ContestEntry, ContestEntry.contest_id == Contest.id)
        .where(ContestEntry.user_id == user.id, ContestEntry.finished_at.is_(None), ContestEntry.started_at >= since)
    )
    return any(exercise_id in ids for ids in open_runs)
