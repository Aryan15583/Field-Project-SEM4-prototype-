"""Content management and moderation - admin role only, every change is audit-logged."""
from typing import Annotated, Literal

import regex
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..config import get_settings
from ..db import get_db
from datetime import datetime, timedelta, timezone

from ..models import AuditLog, Course, Exercise, Feedback, Lesson, LessonAttempt, ReviewItem, Unit, User
from ..security import mfa, tokens
from ..security.deps import audit, is_owner, require_admin
from ..security.ratelimit import limit
from ..services import catalog, gmail_sender, grading, mailer

router = APIRouter(prefix="/api/admin", tags=["admin"])


Admin = Annotated[User, Depends(require_admin)]
DB = Annotated[Session, Depends(get_db)]


class DebugIn(BaseModel):
    on: bool


def _mail_hint(detail: str) -> str:
    """Plain-language next step for the usual reasons a provider refuses (or silently drops) a message."""
    d = detail.lower()
    if "unrecognised ip" in d or "unrecognized ip" in d or "authorised ip" in d or "authorized ip" in d:
        return "Brevo is blocking requests from this server's IP address. In Brevo: Security -> Authorised IPs -> turn the restriction off (or add this server's outbound IPs)."
    if "enable the gmail api" in d or "no gmail account is connected" in d or "invalid_grant" in d:
        return "Open Admin -> Email check and use 'Connect Gmail' (and make sure the Gmail API is enabled in Google Cloud)."
    if "http 401" in d or "key not found" in d or "invalid" in d and "key" in d:
        return "Brevo rejected the API key. Create a new v3 API key (it starts with xkeysib-) and put it in BREVO_API_KEY."
    if "sender" in d:
        return "Brevo does not accept the sender address. In Brevo: Senders, Domains & Dedicated IPs -> Senders -> add and verify exactly the address in MAIL_FROM."
    if "http 4" in d:
        return "Brevo refused the message - read its reason above."
    if "could not reach" in d:
        return "The server could not connect to Brevo (network problem or timeout). Try again in a minute."
    if "not set" in d:
        return "Email settings are incomplete on the server (BREVO_API_KEY and MAIL_FROM, or the SMTP_* settings)."
    return ""


@router.post("/test-email", dependencies=[Depends(limit("admin_test_email", 5))])
def send_test_email(request: Request, admin: Admin, db: DB):
    """Sends a test email to the ADMIN'S OWN address and reports exactly what the mail provider answered - the quickest
    way to see why codes are not arriving. Never sends anywhere else, so it cannot be used to mail other people."""
    s = get_settings()
    gmail = gmail_sender.status() if s.gmail_api_enabled else {"connected": False}
    if gmail["connected"]:
        mode, sender = "gmail", gmail["email"]
    else:
        mode = "brevo" if s.brevo_api_key else "smtp" if s.smtp_host else "not configured"
        sender = (s.mail_from or s.smtp_from or s.smtp_username) if mode != "not configured" else ""
    try:
        note = mailer.send(
            admin.email,
            f"Test email from {s.app_name}",
            f"This is a test email from {s.app_name}. If you can read it, sign-in codes can reach you too.",
        )
        result = {"ok": True, "detail": note or "sent"}
    except mailer.MailError as exc:
        result = {"ok": False, "detail": exc.detail or str(exc)}
    audit(db, request, "admin_test_email_ok" if result["ok"] else "admin_test_email_failed", user_id=admin.id)
    db.commit()
    return {**result, "to": admin.email, "provider": mode, "from": sender, "hint": "" if result["ok"] else _mail_hint(result["detail"]),
            "next": ("Brevo says it accepted the message. If it is not in your inbox, check Spam/Promotions, and Brevo -> Transactional -> Logs for its delivery status." if mode == "brevo"
                     else "Gmail sent it. Look in your inbox (and Spam). Messages sent as your own address to your own address can land in Sent/All Mail - try a different recipient too." if mode == "gmail" else "") if result["ok"] else ""}


@router.post("/debug")
def set_debug_mode(body: DebugIn, request: Request, user: Admin, db: DB):
    """Admin-only debug mode: every lesson open and shown completed, unlimited hearts, ∞ XP / streak (display only -
    nothing is saved), and a TEST certificate for every course. Turning it off removes those test certificates."""
    from ..schemas import me_out
    from ..services import certificates

    user.debug_mode = body.on
    if body.on:
        certificates.issue_all_debug(db, user)
    else:
        certificates.drop_debug(db, user)
    audit(db, request, "admin_debug_on" if body.on else "admin_debug_off", user_id=user.id)
    db.commit()
    return me_out(db, user)

Short = Annotated[str, Field(min_length=1, max_length=200)]


class ExerciseIn(BaseModel):
    kind: Literal["mcq", "fill", "order", "code", "run"]
    prompt: str = Field(min_length=1, max_length=1000)
    code: str | None = Field(None, max_length=4000)
    data: dict = Field(default_factory=dict)
    solution: dict = Field(default_factory=dict)
    explanation: str = Field("", max_length=1000)
    hint: str = Field("", max_length=500)

    @model_validator(mode="after")
    def check_shape(self):
        d, s = self.data, self.solution
        if self.kind == "mcq":
            opts = d.get("options")
            if not (isinstance(opts, list) and 2 <= len(opts) <= 6 and all(isinstance(o, str) and len(o) <= 200 for o in opts)):
                raise ValueError("mcq needs 2-6 string options")
            if not (isinstance(s.get("index"), int) and 0 <= s["index"] < len(opts)):
                raise ValueError("mcq solution.index out of range")
        elif self.kind == "fill":
            acc = s.get("accepted")
            if not (isinstance(acc, list) and 1 <= len(acc) <= 10 and all(isinstance(a, str) and a for a in acc)):
                raise ValueError("fill needs solution.accepted (1-10 strings)")
        elif self.kind == "order":
            lines = d.get("lines")
            if not (isinstance(lines, list) and 2 <= len(lines) <= 12 and all(isinstance(l, str) and len(l) <= 200 for l in lines)):
                raise ValueError("order needs 2-12 lines, in the correct order")
        elif self.kind == "code":
            pats = s.get("patterns")
            if not (isinstance(pats, list) and 1 <= len(pats) <= 10):
                raise ValueError("code needs solution.patterns (1-10 regexes)")
            for p in pats + list(s.get("forbid", [])):
                if not isinstance(p, str) or len(p) > 300:
                    raise ValueError("pattern too long")
                try:
                    regex.compile(p)
                except regex.error as exc:
                    raise ValueError(f"invalid regex {p!r}: {exc}") from exc
        elif self.kind == "run":
            _check_run(d, s)
        return self


RUN_LANGS = {"python", "javascript", "typescript", "git", "sql", "html", "java", "c", "cpp"}
TEST_KEYS = {"name", "stdin", "append", "selector", "prop"}


def _check_run(d: dict, s: dict) -> None:
    if d.get("language") not in RUN_LANGS:
        raise ValueError(f"run.language must be one of {sorted(RUN_LANGS)}")
    tests = d.get("tests")
    if not (isinstance(tests, list) and 1 <= len(tests) <= grading.MAX_TESTS):
        raise ValueError(f"run needs 1-{grading.MAX_TESTS} tests")
    for t in tests:
        if not isinstance(t, dict) or not set(t) <= TEST_KEYS or not all(isinstance(v, str) and len(v) <= 2000 for v in t.values()):
            raise ValueError(f"each test is an object with string keys from {sorted(TEST_KEYS)}")
        if d["language"] == "html" and not (t.get("selector") and t.get("prop")):
            raise ValueError("html tests need selector and prop")
    expected = s.get("expected")
    if not (isinstance(expected, list) and len(expected) == len(tests) and all(isinstance(e, str) for e in expected)):
        raise ValueError("run solution.expected must list one output string per test")
    for key in ("require", "forbid", "fallback"):
        for p in s.get(key, []):
            if not isinstance(p, str) or len(p) > 300:
                raise ValueError(f"{key} patterns must be strings under 300 chars")
            try:
                regex.compile(p)
            except regex.error as exc:
                raise ValueError(f"invalid regex {p!r}: {exc}") from exc
    if d["language"] in {"java", "c", "cpp"} and not s.get("fallback"):
        raise ValueError("java/c/cpp run exercises need solution.fallback patterns (used when no sandbox runner)")
    if not isinstance(d.get("setup", ""), str) or len(d.get("setup", "")) > 4000:
        raise ValueError("setup must be a string under 4000 chars")


class LessonIn(BaseModel):
    unit_id: int
    title: Short
    intro: str = Field("", max_length=4000)
    xp_reward: int = Field(10, ge=1, le=50)
    exercises: list[ExerciseIn] = Field(min_length=1, max_length=20)


class CourseIn(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9-]{2,40}$")
    title: Short
    description: str = Field("", max_length=400)
    icon: str = Field("{}", max_length=8)


class UnitIn(BaseModel):
    course_id: int
    title: Short


class ActiveIn(BaseModel):
    active: bool


@router.get("/tree")
def tree(_: Admin, db: DB):
    courses = db.scalars(select(Course).order_by(Course.position).options(selectinload(Course.units).selectinload(Unit.lessons))).all()
    return [
        {"id": c.id, "slug": c.slug, "title": c.title,
         "units": [{"id": u.id, "title": u.title, "lessons": [{"id": l.id, "title": l.title} for l in u.lessons]} for u in c.units]}
        for c in courses
    ]


@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: int, _: Admin, db: DB):
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    return {
        "id": lesson.id, "unit_id": lesson.unit_id, "title": lesson.title, "intro": lesson.intro, "xp_reward": lesson.xp_reward,
        "exercises": [
            {"kind": e.kind, "prompt": e.prompt, "code": e.code, "data": e.data, "solution": e.solution,
             "explanation": e.explanation, "hint": e.hint}
            for e in lesson.exercises
        ],
    }


def _apply_exercises(lesson: Lesson, items: list[ExerciseIn]) -> None:
    lesson.exercises.clear()
    for i, e in enumerate(items):
        lesson.exercises.append(Exercise(position=i, **e.model_dump()))


@router.post("/courses", status_code=201)
def create_course(body: CourseIn, request: Request, admin: Admin, db: DB):
    if db.scalar(select(Course.id).where(Course.slug == body.slug)):
        raise HTTPException(409, "Slug already exists")
    pos = (db.scalar(select(func.max(Course.position))) or 0) + 1
    course = Course(position=pos, **body.model_dump())
    db.add(course)
    db.flush()
    audit(db, request, "admin_course_create", admin.id, body.slug)
    db.commit()
    catalog.invalidate()
    return {"id": course.id}


@router.post("/units", status_code=201)
def create_unit(body: UnitIn, request: Request, admin: Admin, db: DB):
    if db.get(Course, body.course_id) is None:
        raise HTTPException(404, "Course not found")
    pos = (db.scalar(select(func.max(Unit.position)).where(Unit.course_id == body.course_id)) or 0) + 1
    unit = Unit(course_id=body.course_id, title=body.title, position=pos)
    db.add(unit)
    db.flush()
    audit(db, request, "admin_unit_create", admin.id, body.title)
    db.commit()
    catalog.invalidate()
    return {"id": unit.id}


@router.post("/lessons", status_code=201)
def create_lesson(body: LessonIn, request: Request, admin: Admin, db: DB):
    if db.get(Unit, body.unit_id) is None:
        raise HTTPException(404, "Unit not found")
    pos = (db.scalar(select(func.max(Lesson.position)).where(Lesson.unit_id == body.unit_id)) or 0) + 1
    lesson = Lesson(unit_id=body.unit_id, title=body.title, intro=body.intro, xp_reward=body.xp_reward, position=pos)
    _apply_exercises(lesson, body.exercises)
    db.add(lesson)
    db.flush()
    audit(db, request, "admin_lesson_create", admin.id, f"{lesson.id}:{body.title}")
    db.commit()
    catalog.invalidate()
    return {"id": lesson.id}


@router.put("/lessons/{lesson_id}")
def update_lesson(lesson_id: int, body: LessonIn, request: Request, admin: Admin, db: DB):
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    lesson.title, lesson.intro, lesson.xp_reward = body.title, body.intro, body.xp_reward
    _apply_exercises(lesson, body.exercises)
    lesson.content_hash = None  # customised: curriculum sync will no longer overwrite it
    audit(db, request, "admin_lesson_update", admin.id, str(lesson_id))
    db.commit()
    catalog.invalidate()
    return {"id": lesson.id}


@router.delete("/lessons/{lesson_id}")
def delete_lesson(lesson_id: int, request: Request, admin: Admin, db: DB):
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    db.delete(lesson)
    audit(db, request, "admin_lesson_delete", admin.id, f"{lesson_id}:{lesson.title}")
    db.commit()
    catalog.invalidate()
    return {"ok": True}


@router.get("/users")
def users(_: Admin, db: DB, limit: int = Query(100, ge=1, le=500), q: str = Query("", max_length=120)):
    query = select(User).order_by((User.role == "admin").desc(), User.created_at.desc()).limit(limit)
    if q.strip():
        like = f"%{q.strip().lower()}%"
        query = query.where(func.lower(User.email).like(like) | func.lower(User.name).like(like))
    return [
        {"id": u.id, "email": u.email, "name": u.name, "role": u.role, "owner": is_owner(u), "active": u.is_active,
         "mfa": u.mfa_enabled, "xp": u.xp_total, "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None}
        for u in db.scalars(query).all()
    ]


class RoleIn(BaseModel):
    role: Literal["admin", "learner"]
    code: str = Field(min_length=6, max_length=12)  # the acting admin's current 2-step code (re-confirmation)


@router.post("/confirm-code", dependencies=[Depends(limit("admin_confirm", 5))])
def send_confirm_code(request: Request, admin: Admin, db: DB):
    """Email a fresh code to an admin who confirms with emailed codes (authenticator users just open their app)."""
    if admin.mfa_method != "email":
        return {"method": "totp"}
    from .auth import _send_email_code

    return {"method": "email", **_send_email_code(db, request, admin, resend=True)}


@router.post("/users/{user_id}/role", dependencies=[Depends(limit("admin_role", 10))])
def set_role(user_id: int, body: RoleIn, request: Request, admin: Admin, db: DB):
    """Grant or remove admin access. Only admins can do this, and they must re-enter a 2-step code."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    if user.id == admin.id:
        raise HTTPException(400, "You can't change your own role")
    if is_owner(user):
        raise HTTPException(403, "Owner accounts (ADMIN_EMAILS) are always admins")
    if body.role == "admin" and not (user.is_active and user.mfa_enabled):
        raise HTTPException(400, "Only active accounts with 2-step verification set up can become admins")
    if mfa.is_locked(admin):
        raise HTTPException(429, "Too many failed attempts. Try again later.")
    ok = mfa.verify_email_code(admin, body.code) if admin.mfa_method == "email" else mfa.verify_totp(admin, body.code)
    if not ok:
        mfa.register_failure(admin)
        audit(db, request, "admin_role_confirm_failed", admin.id, f"user={user_id}")
        db.commit()
        raise HTTPException(400, "That code didn't match. Check it and try again.")
    admin.mfa_failed_count = 0
    if user.role != body.role:
        user.role = body.role  # checked on every request, so a removed admin loses access immediately
        audit(db, request, "admin_role_change", admin.id, f"user={user_id} {user.email} role={body.role}")
    db.commit()
    return {"ok": True, "role": user.role}


@router.post("/users/{user_id}/active")
def set_active(user_id: int, body: ActiveIn, request: Request, admin: Admin, db: DB):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    if user.id == admin.id:
        raise HTTPException(400, "You can't disable your own account")
    if is_owner(user):
        raise HTTPException(403, "Owner accounts can't be disabled here")
    if user.role == "admin" and not is_owner(admin):
        raise HTTPException(403, "Only an owner can disable another admin")
    user.is_active = body.active
    if not body.active:
        user.token_version += 1  # kill access tokens immediately
        tokens.revoke_all_for_user(db, user.id)
    audit(db, request, "admin_user_active", admin.id, f"user={user_id} active={body.active}")
    db.commit()
    return {"ok": True}


@router.get("/audit")
def audit_log(_: Admin, db: DB, limit: int = Query(100, ge=1, le=500)):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)).all()
    return [
        {"id": r.id, "user_id": r.user_id, "event": r.event, "ip": r.ip, "detail": r.detail, "at": r.created_at.isoformat()}
        for r in rows
    ]


# --- learner feedback (sent from Profile, see routers/feedback.py) ---

class FeedbackStatusIn(BaseModel):
    status: Literal["new", "read", "done"]


class FeedbackFlagsIn(BaseModel):
    starred: bool | None = None
    bookmarked: bool | None = None


def _feedback_out(f: Feedback, u: User | None) -> dict:
    return {"id": f.id, "category": f.category, "rating": f.rating, "message": f.message, "page": f.page, "status": f.status,
            "starred": bool(f.starred), "bookmarked": bool(f.bookmarked), "at": f.created_at.isoformat(), "user": {"id": u.id, "name": u.name, "email": u.email} if u else None}


@router.get("/feedback")
def feedback_list(_: Admin, db: DB, status: Literal["all", "new", "read", "done", "starred", "bookmarked"] = "all", limit: int = Query(200, ge=1, le=500)):
    query = select(Feedback, User).join(User, User.id == Feedback.user_id, isouter=True).order_by(Feedback.id.desc()).limit(limit)
    if status == "starred":
        query = query.where(Feedback.starred.is_(True))
    elif status == "bookmarked":
        query = query.where(Feedback.bookmarked.is_(True))
    elif status != "all":
        query = query.where(Feedback.status == status)
    counts = dict(db.execute(select(Feedback.status, func.count()).group_by(Feedback.status)).all())
    counts = {k: counts.get(k, 0) for k in ("new", "read", "done")}
    counts["starred"] = db.scalar(select(func.count()).select_from(Feedback).where(Feedback.starred.is_(True))) or 0
    counts["bookmarked"] = db.scalar(select(func.count()).select_from(Feedback).where(Feedback.bookmarked.is_(True))) or 0
    return {"items": [_feedback_out(f, u) for f, u in db.execute(query).all()], "counts": counts}


@router.get("/feedback/trends")
def feedback_trends(_: Admin, db: DB, weeks: int = Query(8, ge=1, le=26)):
    """What feedback says over time: ratings, categories, the screens it is about, and how much comes in each week."""
    since = datetime.now(timezone.utc) - timedelta(weeks=weeks)
    rows = db.execute(select(Feedback.rating, Feedback.category, Feedback.page, Feedback.created_at).where(Feedback.created_at >= since)).all()
    rated = [r.rating for r in rows if r.rating]
    by_page: dict[str, list] = {}
    for r in rows:
        page = (r.page or "").split("?")[0].strip() or "(not given)"
        by_page.setdefault(page, []).append(r.rating)
    week0 = datetime.now(timezone.utc).date()
    week0 -= timedelta(days=week0.weekday())  # this week's Monday
    per_week = {week0 - timedelta(weeks=i): {"count": 0, "ratings": []} for i in range(weeks)}
    for r in rows:
        d = (r.created_at if r.created_at.tzinfo else r.created_at.replace(tzinfo=timezone.utc)).date()
        monday = d - timedelta(days=d.weekday())
        if monday in per_week:
            per_week[monday]["count"] += 1
            if r.rating:
                per_week[monday]["ratings"].append(r.rating)
    avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
    return {
        "weeks": weeks,
        "total": len(rows),
        "avg_rating": avg(rated),
        "ratings": {str(n): sum(1 for x in rated if x == n) for n in range(1, 6)},
        "categories": {c: sum(1 for r in rows if r.category == c) for c in ("bug", "idea", "content", "other")},
        "pages": sorted(
            ({"page": p, "count": len(rs), "avg_rating": avg([x for x in rs if x])} for p, rs in by_page.items()),
            key=lambda x: (-x["count"], x["page"]),
        )[:10],
        "per_week": [{"week": w.isoformat(), "count": v["count"], "avg_rating": avg(v["ratings"])} for w, v in sorted(per_week.items())],
    }


@router.get("/stats/lessons")
def lesson_stats(_: Admin, db: DB, course: str = Query(..., max_length=40), days: int = Query(30, ge=1, le=365)):
    """Where learners struggle in one course: lessons people start and leave unfinished, and the most-missed questions."""
    c = db.scalar(select(Course).where(Course.slug == course))
    if c is None:
        raise HTTPException(404, "Course not found")
    since = datetime.now(timezone.utc) - timedelta(days=days)
    lesson_rows = db.execute(
        select(Lesson.id, Lesson.title, Unit.title, Unit.position, Lesson.position).join(Unit, Unit.id == Lesson.unit_id).where(Unit.course_id == c.id)
    ).all()
    meta = {r[0]: {"lesson_id": r[0], "lesson": r[1], "unit": r[2], "order": (r[3], r[4])} for r in lesson_rows}
    attempts = db.execute(
        select(LessonAttempt.lesson_id, LessonAttempt.completed_at, LessonAttempt.mistakes, LessonAttempt.user_id)
        .where(LessonAttempt.lesson_id.in_(meta), LessonAttempt.started_at >= since)
    ).all() if meta else []
    per: dict[int, dict] = {}
    for lid, done, mistakes, uid in attempts:
        s = per.setdefault(lid, {"starts": 0, "finishes": 0, "mistakes": 0, "learners": set()})
        s["starts"] += 1
        s["learners"].add(uid)
        if done is not None:
            s["finishes"] += 1
            s["mistakes"] += mistakes or 0
    lessons = []
    for lid, s in per.items():
        lessons.append({
            **{k: v for k, v in meta[lid].items() if k != "order"},
            "starts": s["starts"], "finishes": s["finishes"], "learners": len(s["learners"]),
            "quit_rate": round(100 * (s["starts"] - s["finishes"]) / s["starts"]),
            "mistakes_per_finish": round(s["mistakes"] / s["finishes"], 1) if s["finishes"] else None,
        })
    lessons.sort(key=lambda x: (-x["quit_rate"], -x["starts"]))
    missed = db.execute(
        select(Exercise.id, Exercise.kind, Exercise.prompt, Exercise.lesson_id, func.sum(ReviewItem.lapses), func.count(ReviewItem.id))
        .join(ReviewItem, ReviewItem.exercise_id == Exercise.id)
        .where(Exercise.lesson_id.in_(meta), ReviewItem.lapses > 0)
        .group_by(Exercise.id, Exercise.kind, Exercise.prompt, Exercise.lesson_id)
        .order_by(func.sum(ReviewItem.lapses).desc())
        .limit(15)
    ).all() if meta else []
    return {
        "course": c.slug, "days": days,
        "totals": {"starts": sum(s["starts"] for s in per.values()), "finishes": sum(s["finishes"] for s in per.values()),
                   "learners": len(set().union(*(s["learners"] for s in per.values()))) if per else 0},
        "lessons": lessons[:20],
        "missed": [{"exercise_id": e, "kind": k, "prompt": (p or "")[:160], "lesson_id": l, "lesson": meta[l]["lesson"], "misses": int(m or 0), "learners": n}
                   for e, k, p, l, m, n in missed],
    }


@router.post("/feedback/{feedback_id}/status")
def feedback_status(feedback_id: int, body: FeedbackStatusIn, request: Request, admin: Admin, db: DB):
    fb = db.get(Feedback, feedback_id)
    if fb is None:
        raise HTTPException(404, "Feedback not found")
    if fb.status != body.status:
        fb.status = body.status
        audit(db, request, "admin_feedback_status", admin.id, f"id={feedback_id} status={body.status}")
    db.commit()
    return {"ok": True, "status": fb.status}


@router.post("/feedback/{feedback_id}/flags")
def feedback_flags(feedback_id: int, body: FeedbackFlagsIn, request: Request, admin: Admin, db: DB):
    changes = body.model_dump(exclude_none=True)
    if not changes:
        raise HTTPException(422, "Nothing to change")
    fb = db.get(Feedback, feedback_id)
    if fb is None:
        raise HTTPException(404, "Feedback not found")
    for name, value in changes.items():
        setattr(fb, name, value)
    audit(db, request, "admin_feedback_flags", admin.id, f"id={feedback_id} " + " ".join(f"{k}={v}" for k, v in changes.items()))
    db.commit()
    return {"ok": True, "starred": bool(fb.starred), "bookmarked": bool(fb.bookmarked)}


@router.delete("/feedback/{feedback_id}")
def feedback_delete(feedback_id: int, request: Request, admin: Admin, db: DB):
    fb = db.get(Feedback, feedback_id)
    if fb is None:
        raise HTTPException(404, "Feedback not found")
    db.delete(fb)
    audit(db, request, "admin_feedback_delete", admin.id, f"id={feedback_id}")
    db.commit()
    return {"ok": True}
