"""Feedback and improvement ideas from signed-in learners. Admins read them in Admin -> Feedback (see admin.py)."""
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Feedback, User
from ..security.deps import audit, get_current_user
from ..security.ratelimit import check, limit

router = APIRouter(prefix="/api/feedback", tags=["feedback"])

CurrentUser = Annotated[User, Depends(get_current_user)]
DB = Annotated[Session, Depends(get_db)]

PER_HOUR = 5  # per account (not per IP: a whole classroom can share one IP address)
PER_DAY = 10  # per account: enough for real feedback, too few to flood the inbox


class FeedbackIn(BaseModel):
    category: Literal["bug", "idea", "content", "other"]
    message: str = Field(min_length=10, max_length=2000)
    rating: int | None = Field(default=None, ge=1, le=5)
    page: str | None = Field(default=None, max_length=200)

    @field_validator("message", "page")
    @classmethod
    def _clean(cls, v: str | None) -> str | None:
        if v is None:
            return v
        # keep newlines and tabs, drop other control characters
        v = "".join(ch for ch in v if ch in "\n\t" or ch >= " ").strip()
        return v or None


# The per-IP limit is only a loose abuse cap; the real limits are per account, checked once we know who is sending.
@router.post("", status_code=201, dependencies=[Depends(limit("feedback_ip", 30, 3600))])
def send_feedback(body: FeedbackIn, request: Request, user: CurrentUser, db: DB):
    if not body.message or len(body.message) < 10:
        raise HTTPException(422, "Please write at least 10 characters.")
    allowed, retry = check(f"feedback:u{user.id}", PER_HOUR, 3600)
    if not allowed:
        raise HTTPException(429, "You've sent a lot of feedback this hour - please try again a bit later.", headers={"Retry-After": str(retry)})
    since = datetime.now(timezone.utc) - timedelta(days=1)
    recent = db.scalar(select(func.count()).select_from(Feedback).where(Feedback.user_id == user.id, Feedback.created_at >= since))
    if recent >= PER_DAY:
        raise HTTPException(429, "Thanks for all the feedback! You've reached today's limit - please try again tomorrow.")
    fb = Feedback(user_id=user.id, category=body.category, rating=body.rating, message=body.message, page=body.page)
    db.add(fb)
    db.flush()
    audit(db, request, "feedback_sent", user.id, f"id={fb.id} {body.category}")
    db.commit()
    return {"ok": True, "id": fb.id}
