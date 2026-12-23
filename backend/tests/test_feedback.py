from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import AuditLog, Feedback

from .conftest import enroll, future_code


def _send(client, **kw):
    body = {"category": "idea", "message": "Please add a Rust course, I'd love that.", **kw}
    return client.post("/api/feedback", json=body)


def test_learner_sends_feedback_and_admin_reads_it(client):
    enroll(client, "bob@example.com", "Bob")
    r = _send(client, rating=4, page="Learn")
    assert r.status_code == 201, r.text
    fid = r.json()["id"]
    # learners can't read the inbox
    assert client.get("/api/admin/feedback").status_code == 404
    client.post("/api/auth/logout")

    enroll(client, "admin@example.com", "Ada")  # an owner (ADMIN_EMAILS) is an admin
    data = client.get("/api/admin/feedback").json()
    assert data["counts"] == {"new": 1, "read": 0, "done": 0}
    item = data["items"][0]
    assert item["id"] == fid and item["category"] == "idea" and item["rating"] == 4 and item["page"] == "Learn"
    assert item["user"]["email"] == "bob@example.com" and item["status"] == "new"

    assert client.post(f"/api/admin/feedback/{fid}/status", json={"status": "done"}).json() == {"ok": True, "status": "done"}
    assert client.get("/api/admin/feedback?status=new").json()["items"] == []
    assert client.get("/api/admin/feedback?status=done").json()["counts"]["done"] == 1
    assert client.delete(f"/api/admin/feedback/{fid}").json() == {"ok": True}
    assert client.get("/api/admin/feedback").json()["items"] == []
    with SessionLocal() as db:
        events = set(db.scalars(select(AuditLog.event)))
    assert {"feedback_sent", "admin_feedback_status", "admin_feedback_delete"} <= events


def test_feedback_needs_sign_in_and_valid_input(client):
    assert _send(client).status_code == 401
    enroll(client)
    assert _send(client, message="too short").status_code == 422
    assert _send(client, category="spam").status_code == 422
    assert _send(client, rating=9).status_code == 422
    assert _send(client, message="x" * 2001).status_code == 422
    # control characters are dropped, newlines kept
    r = _send(client, message="Line one\x00\x07\nLine two is here")
    assert r.status_code == 201
    with SessionLocal() as db:
        assert db.get(Feedback, r.json()["id"]).message == "Line one\nLine two is here"


def test_feedback_is_limited_per_account_not_per_ip(client):
    enroll(client, "bob@example.com", "Bob")
    assert _send(client, message="no").status_code == 422  # rejected input doesn't use up the allowance
    codes = [_send(client).status_code for _ in range(6)]
    assert codes[:5] == [201] * 5 and codes[5] == 429
    client.post("/api/auth/logout")
    # a classmate on the same network (same IP) can still send
    enroll(client, "cat@example.com", "Cat")
    assert _send(client).status_code == 201


def test_feedback_in_export_and_deleted_with_account(client):
    totp = enroll(client, "bob@example.com", "Bob")
    assert _send(client).status_code == 201
    exported = client.get("/api/account/export").json()["feedback"]
    assert len(exported) == 1 and exported[0]["category"] == "idea"
    assert client.post("/api/account/delete", json={"code": future_code(totp)}).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Feedback)) == 0
