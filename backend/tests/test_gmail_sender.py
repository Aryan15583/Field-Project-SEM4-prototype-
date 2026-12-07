"""Sending sign-in email through a connected Gmail account (Gmail API). Google is faked; nothing leaves the machine."""
import base64
import email
import email.policy
from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal
from app.models import AuditLog, GmailSender, User
from app.security import mfa
from app.services import gmail_sender, mailer

from .conftest import enroll

GOOD_TOKEN_RESPONSE = {"refresh_token": "1//refresh-secret", "scope": "openid email https://www.googleapis.com/auth/gmail.send", "id_token": "idt"}


@pytest.fixture(autouse=True)
def gmail_env(monkeypatch):
    monkeypatch.setenv("GMAIL_API_ENABLED", "true")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "cid.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("PUBLIC_URL", "https://codeingo.example")
    get_settings.cache_clear()
    gmail_sender._cache.update(token="", exp=0.0)
    yield
    get_settings.cache_clear()


def _owner(client):
    return enroll(client, "admin@example.com", "Owner")  # ADMIN_EMAILS in the test setup: the owner


def _begin(client):
    r = client.post("/api/admin/gmail/connect")
    assert r.status_code == 200, r.text
    url = r.json()["url"]
    return url, parse_qs(urlparse(url).query)


def _fake_google(monkeypatch, token_response=None, email_addr="sender@gmail.com"):
    async def exchange(code, verifier):
        assert code == "the-code" and len(verifier) > 40
        return dict(token_response if token_response is not None else GOOD_TOKEN_RESPONSE)

    monkeypatch.setattr(gmail_sender, "exchange_code", exchange)
    monkeypatch.setattr(gmail_sender, "verified_email", lambda token, nonce: email_addr)


def _stored():
    with SessionLocal() as db:
        return db.get(GmailSender, 1)


# ---------------------------------------------------------------- connecting
def test_connect_asks_google_for_send_only_offline_access_with_pkce(client):
    _owner(client)
    url, q = _begin(client)
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert q["scope"] == ["openid email https://www.googleapis.com/auth/gmail.send"]  # send only - it cannot read the inbox
    assert q["access_type"] == ["offline"] and "consent" in q["prompt"][0]
    assert q["redirect_uri"] == ["https://codeingo.example/api/admin/gmail/callback"]
    assert q["code_challenge_method"] == ["S256"] and q["code_challenge"] and q["state"] and q["nonce"]
    assert "cg_gmail" in client.cookies


def test_only_the_owner_can_connect_or_disconnect(client):
    enroll(client, "bob@example.com", "Bob")
    assert client.post("/api/admin/gmail/connect").status_code == 404  # learners: the admin API does not exist
    assert client.get("/api/admin/gmail/status").status_code == 404
    with SessionLocal() as db:  # an admin who is not the owner
        db.scalar(select(User).where(User.email == "bob@example.com")).role = "admin"
        db.commit()
    assert client.get("/api/admin/gmail/status").json()["owner"] is False
    assert client.post("/api/admin/gmail/connect").status_code == 403
    assert client.post("/api/admin/gmail/disconnect").status_code == 403


def test_callback_stores_an_encrypted_refresh_token_and_the_account(client, monkeypatch):
    _owner(client)
    _, q = _begin(client)
    _fake_google(monkeypatch)
    r = client.get("/api/admin/gmail/callback", params={"code": "the-code", "state": q["state"][0]}, follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == "https://codeingo.example/admin?gmail=connected"
    row = _stored()
    assert row.email == "sender@gmail.com"
    assert "1//refresh-secret" not in row.refresh_token_enc and mfa.decrypt(row.refresh_token_enc) == "1//refresh-secret"  # encrypted at rest
    st = client.get("/api/admin/gmail/status").json()
    assert st["connected"] and st["email"] == "sender@gmail.com" and st["enabled"] and "refresh" not in str(st)
    with SessionLocal() as db:
        assert "gmail_connected" in [e for (e,) in db.execute(select(AuditLog.event))]


@pytest.mark.parametrize("why", ["wrong_state", "no_refresh_token", "no_send_scope", "not_the_owner", "no_cookie"])
def test_callback_refuses_and_stores_nothing(client, monkeypatch, why):
    _owner(client)
    _, q = _begin(client)
    state = "forged-state" if why == "wrong_state" else q["state"][0]
    resp = dict(GOOD_TOKEN_RESPONSE)
    if why == "no_refresh_token":
        resp.pop("refresh_token")
    if why == "no_send_scope":
        resp["scope"] = "openid email"
    _fake_google(monkeypatch, resp)
    if why == "not_the_owner":
        with SessionLocal() as db:
            db.scalar(select(User).where(User.email == "admin@example.com")).role = "learner"
            db.commit()
    if why == "no_cookie":
        client.cookies.delete("cg_gmail")
    r = client.get("/api/admin/gmail/callback", params={"code": "the-code", "state": state}, follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"].endswith("/admin?gmail=failed"), why
    assert _stored() is None


def test_cancelling_on_googles_page_is_not_an_error(client):
    _owner(client)
    _begin(client)
    r = client.get("/api/admin/gmail/callback", params={"error": "access_denied"}, follow_redirects=False)
    assert r.headers["location"].endswith("/admin?gmail=cancelled") and _stored() is None


# ---------------------------------------------------------------- sending
class _Resp:
    def __init__(self, status=200, body=None):
        self.status_code, self._body = status, body if body is not None else {}
        self.text = str(self._body)

    def json(self):
        return self._body


def _connect_directly():
    gmail_sender.save_connection("sender@gmail.com", "1//refresh-secret", None)


def _fake_http(monkeypatch, send_statuses=(200,), token_error=None):
    calls = {"token": 0, "send": [], "raw": None}
    statuses = list(send_statuses)

    def post(url, **kw):
        if url == gmail_sender.TOKEN_URL:
            calls["token"] += 1
            assert kw["data"]["refresh_token"] == "1//refresh-secret" and kw["data"]["grant_type"] == "refresh_token"
            return _Resp(400, token_error) if token_error else _Resp(200, {"access_token": f"at{calls['token']}", "expires_in": 3600})
        if url == gmail_sender.SEND_URL:
            status = statuses.pop(0) if len(statuses) > 1 else statuses[0]
            calls["send"].append(kw["headers"]["Authorization"])
            calls["raw"] = kw["json"]["raw"]
            if status == 200:
                return _Resp(200, {"id": "msg-1"})
            if status == 401:
                return _Resp(401, {"error": {"status": "UNAUTHENTICATED", "message": "expired"}})
            return _Resp(status, {"error": {"status": "PERMISSION_DENIED", "message": "Gmail API has not been used in project 1 before or it is disabled."}})
        raise AssertionError(url)

    monkeypatch.setattr(gmail_sender.httpx, "post", post)
    return calls


def test_mail_goes_out_through_gmail_as_the_connected_account(client, monkeypatch):
    _connect_directly()
    calls = _fake_http(monkeypatch)
    note = mailer.send("learner@example.com", "123456 is your Codeingo verification code", "Your code is 123456", "<b>123456</b>", {"List-Unsubscribe": "<https://x.example/u>"})
    assert "msg-1" in note and "sender@gmail.com" in note
    assert calls["send"] == ["Bearer at1"]
    msg = email.message_from_bytes(base64.urlsafe_b64decode(calls["raw"]), policy=email.policy.default)
    assert msg["To"] == "learner@example.com" and msg["Subject"] == "123456 is your Codeingo verification code"
    assert "sender@gmail.com" in msg["From"] and msg["List-Unsubscribe"] == "<https://x.example/u>"
    assert "123456" in msg.get_body(("plain",)).get_content() and msg.get_body(("html",)) is not None


def test_access_token_is_reused_and_refreshed_after_a_401(client, monkeypatch):
    _connect_directly()
    calls = _fake_http(monkeypatch)
    mailer.send("a@example.com", "s", "t")
    mailer.send("b@example.com", "s", "t")
    assert calls["token"] == 1  # one short-lived token served both mails
    calls = _fake_http(monkeypatch, send_statuses=(401, 200))
    gmail_sender._cache.update(token="stale", exp=10**12)
    mailer.send("c@example.com", "s", "t")
    assert calls["token"] == 1 and calls["send"] == ["Bearer stale", "Bearer at1"]  # stale token -> fetch a fresh one -> retry once


def test_gmail_errors_are_explained_to_the_admin(client, monkeypatch):
    _connect_directly()
    _fake_http(monkeypatch, send_statuses=(403,))
    with pytest.raises(mailer.MailError) as e:
        mailer.send("a@example.com", "s", "t")
    assert "HTTP 403" in e.value.detail and "Enable the Gmail API" in e.value.detail

    gmail_sender._cache.update(token="", exp=0.0)
    _fake_http(monkeypatch, token_error={"error": "invalid_grant", "error_description": "Token has been expired or revoked."})
    with pytest.raises(mailer.MailError) as e:
        mailer.send("a@example.com", "s", "t")
    assert "Reconnect Gmail" in e.value.detail and "7 days" in e.value.detail


def test_without_a_connected_account_it_falls_back_to_brevo(client, monkeypatch):
    seen = []
    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test")
    monkeypatch.setenv("MAIL_FROM", "Codeingo <s@example.com>")
    get_settings.cache_clear()
    monkeypatch.setattr(mailer, "_send_brevo", lambda *a, **k: seen.append("brevo") or "brevo ok")
    assert mailer.send("a@example.com", "s", "t") == "brevo ok" and seen == ["brevo"]
    _connect_directly()
    monkeypatch.setattr(gmail_sender, "send", lambda *a, **k: "gmail ok")
    assert mailer.send("a@example.com", "s", "t") == "gmail ok"  # once connected, Gmail wins


def test_enabled_but_not_connected_says_what_to_do(client, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(type(s), "is_production", property(lambda self: True))  # (just the flag: not the full production checks)
    with pytest.raises(mailer.MailError) as e:
        mailer.send("a@example.com", "s", "t")
    assert "Connect Gmail" in e.value.detail


def test_admin_test_email_reports_gmail(client, monkeypatch):
    _owner(client)
    _connect_directly()
    _fake_http(monkeypatch)
    r = client.post("/api/admin/test-email").json()
    assert r["ok"] and r["provider"] == "gmail" and r["from"] == "sender@gmail.com" and "msg-1" in r["detail"]
    assert r["to"] == "admin@example.com"


def test_disconnect_forgets_the_account_and_revokes_the_permission(client, monkeypatch):
    _owner(client)
    _connect_directly()
    revoked = []
    monkeypatch.setattr(gmail_sender.httpx, "post", lambda url, **kw: revoked.append((url, kw["data"]["token"])) or _Resp(200))
    assert client.post("/api/admin/gmail/disconnect").json() == {"ok": True}
    assert _stored() is None and revoked == [(gmail_sender.REVOKE_URL, "1//refresh-secret")]
    assert client.get("/api/admin/gmail/status").json()["connected"] is False


def test_production_accepts_gmail_as_the_only_email_setup():
    from cryptography.fernet import Fernet

    from app.config import Settings

    base = dict(env="production", secret_key="k" * 40, encryption_key=Fernet.generate_key().decode(), google_client_id="id", google_client_secret="sec",
                cookie_secure=True, dev_login_enabled=False, mail_outbox_file="", brevo_api_key="", smtp_host="", public_url="https://codeingo.example", allow_no_redis=True, database_url="postgresql://u:p@host/db")
    Settings(**base, gmail_api_enabled=True).validate_for_production()  # must not raise: no Brevo, no SMTP
    with pytest.raises(RuntimeError) as e:  # and without it, email must still be configured somehow
        Settings(**base, gmail_api_enabled=False).validate_for_production()
    assert "GMAIL_API_ENABLED=true" in str(e.value)
