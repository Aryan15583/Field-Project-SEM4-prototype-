import pyotp
from sqlalchemy import select

from app.db import SessionLocal
from app.models import AuditLog, User
from app.security import mfa

from .conftest import enroll, future_code


def _id(email):
    with SessionLocal() as db:
        return db.scalar(select(User.id).where(User.email == email))


def _setup(client):
    """bob is a learner; the signed-in account is the owner admin@example.com (from ADMIN_EMAILS)."""
    enroll(client, "bob@example.com", "Bob")
    assert client.get("/api/admin/users").status_code == 404  # hidden from learners
    client.post("/api/auth/logout")
    return enroll(client, "admin@example.com", "Owner")


def test_admin_grants_and_removes_admin_with_a_2fa_code(client):
    totp = _setup(client)
    bob = _id("bob@example.com")
    users = {u["email"]: u for u in client.get("/api/admin/users").json()}
    assert users["admin@example.com"]["owner"] and not users["bob@example.com"]["owner"]
    assert client.get("/api/admin/users", params={"q": "BOB"}).json()[0]["email"] == "bob@example.com"

    assert client.post(f"/api/admin/users/{bob}/role", json={"role": "admin", "code": "000000"}).status_code == 400
    assert client.post(f"/api/admin/users/{bob}/role", json={"role": "admin", "code": future_code(totp)}).json() == {"ok": True, "role": "admin"}
    with SessionLocal() as db:
        events = [e for (e,) in db.execute(select(AuditLog.event))]
    assert "admin_role_confirm_failed" in events and "admin_role_change" in events

    # bob is now an admin, but not an owner
    client.post("/api/auth/logout")
    client.post("/api/auth/dev-login", json={"email": "bob@example.com", "name": "Bob"})
    with SessionLocal() as db:
        bob_totp = pyotp.TOTP(mfa.decrypt(db.get(User, bob).totp_secret_enc))
    assert client.post("/api/auth/2fa/verify", json={"code": future_code(bob_totp)}).status_code == 200
    assert client.get("/api/auth/me").json()["role"] == "admin"
    assert client.get("/api/admin/tree").status_code == 200
    owner = _id("admin@example.com")
    assert client.post(f"/api/admin/users/{owner}/role", json={"role": "learner", "code": "123456"}).status_code == 403
    assert client.post(f"/api/admin/users/{owner}/active", json={"active": False}).status_code == 403
    assert client.post(f"/api/admin/users/{bob}/role", json={"role": "learner", "code": "123456"}).status_code == 400  # not yourself


def test_owner_removes_admin_access_immediately(client):
    totp = _setup(client)
    bob = _id("bob@example.com")
    with SessionLocal() as db:
        db.get(User, bob).role = "admin"
        db.commit()
    assert client.post(f"/api/admin/users/{bob}/role", json={"role": "learner", "code": future_code(totp)}).json()["role"] == "learner"
    with SessionLocal() as db:
        assert db.get(User, bob).role == "learner"


def test_promotion_needs_a_finished_signup(client):
    totp = _setup(client)
    with SessionLocal() as db:
        u = User(email="new@example.com", name="New")
        db.add(u)
        db.commit()
        new = u.id
    assert client.post(f"/api/admin/users/{new}/role", json={"role": "admin", "code": future_code(totp)}).status_code == 400


# ---------------------------------------------------------------- "why are my sign-in emails not arriving?"
def _brevo(monkeypatch, status, body):
    from app.config import get_settings
    from app.services import mailer

    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test")
    monkeypatch.setenv("MAIL_FROM", "Codeingo <sender@example.com>")
    get_settings.cache_clear()
    sent = {}

    class R:
        status_code = status
        text = str(body)

        def json(self):
            return body

    def fake_post(url, json, headers, timeout):
        sent.update(json=json, headers=headers)
        return R()

    monkeypatch.setattr(mailer.httpx, "post", fake_post)
    return sent


def test_admin_test_email_reports_what_the_provider_said(client, monkeypatch):
    from app.config import get_settings

    _setup(client)
    try:
        sent = _brevo(monkeypatch, 201, {"messageId": "<abc@brevo>"})
        r = client.post("/api/admin/test-email").json()
        assert r["ok"] and r["provider"] == "brevo" and r["from"] == "Codeingo <sender@example.com>" and "abc@brevo" in r["detail"]
        assert r["to"] == "admin@example.com" and "Transactional" in r["next"]
        assert sent["json"]["to"] == [{"email": "admin@example.com"}]  # only ever the admin's own address
        assert sent["headers"]["api-key"] == "xkeysib-test" and "xkeysib" not in str(r)  # the key is never echoed back

        _brevo(monkeypatch, 401, "{'message': 'We have detected you are using an unrecognised IP address 1.2.3.4'}")
        r = client.post("/api/admin/test-email").json()
        assert not r["ok"] and "HTTP 401" in r["detail"] and "unrecognised IP" in r["detail"] and "Authorised IPs" in r["hint"]

        _brevo(monkeypatch, 400, "{'message': 'Sender not valid, please check your sender list'}")
        assert "verify exactly the address in MAIL_FROM" in client.post("/api/admin/test-email").json()["hint"]
    finally:
        monkeypatch.delenv("BREVO_API_KEY", raising=False)
        monkeypatch.delenv("MAIL_FROM", raising=False)
        get_settings.cache_clear()


def test_admin_test_email_is_admin_only(client):
    enroll(client, "bob@example.com", "Bob")
    assert client.post("/api/admin/test-email").status_code == 404  # to a learner the admin API does not exist


def test_learner_sign_in_error_does_not_leak_the_provider_reason(client, monkeypatch):
    # the reason is for admins; a learner whose code could not be sent only gets the friendly message
    from app.services import mailer

    def refuse(*a, **k):
        raise mailer.MailError("could not send email", "Brevo refused it: HTTP 401 secret internal details")

    monkeypatch.setattr(mailer, "send", refuse)
    r = client.post("/api/auth/dev-login", json={"email": "carol@example.com", "name": "Carol"})
    r2 = client.post("/api/auth/2fa/email/send", json={"resend": True})
    assert "secret internal details" not in r.text + r2.text
