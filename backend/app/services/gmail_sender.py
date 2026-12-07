"""Sends email through a Gmail account over Google's HTTPS API (the Gmail API).

Why: a mail service such as Brevo cannot send "from" an @gmail.com address - Google forbids anyone but Google to
send as @gmail.com, so those messages fail. The Gmail API sends from Google's own servers, so they are delivered
normally. It needs no domain and no SMTP port (which free hosts block).

How: an admin clicks "Connect Gmail" once (OAuth authorization-code flow with PKCE, scope gmail.send only). We keep
the refresh token, encrypted. To send we trade it for a short-lived access token and POST the message.
The permission can only SEND mail from that one account - it cannot read the inbox.
"""
import base64
import hashlib
import logging
import secrets
import threading
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from urllib.parse import urlencode

import httpx
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from ..config import get_settings
from ..db import SessionLocal
from ..models import GmailSender
from ..security import mfa

log = logging.getLogger("codeingo.gmail")

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
SCOPE = "openid email https://www.googleapis.com/auth/gmail.send"


class GmailError(Exception):
    """Carries the reason in words an admin can act on."""

    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.detail = detail or message


# ---------------------------------------------------------------- connecting (the one-time consent)
def new_flow() -> dict:
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return {"state": secrets.token_urlsafe(24), "nonce": secrets.token_urlsafe(24), "verifier": verifier, "challenge": challenge}


def authorization_url(flow: dict) -> str:
    s = get_settings()
    return AUTH_URL + "?" + urlencode({
        "client_id": s.google_client_id,
        "redirect_uri": s.gmail_callback_url,
        "response_type": "code",
        "scope": SCOPE,
        "state": flow["state"],
        "nonce": flow["nonce"],
        "code_challenge": flow["challenge"],
        "code_challenge_method": "S256",
        "access_type": "offline",  # we need a refresh token, so the connection outlives this browser visit
        "prompt": "consent select_account",  # Google only returns a refresh token when consent is (re)shown
    })


async def exchange_code(code: str, verifier: str) -> dict:
    s = get_settings()
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(TOKEN_URL, data={
            "code": code, "client_id": s.google_client_id, "client_secret": s.google_client_secret,
            "redirect_uri": s.gmail_callback_url, "grant_type": "authorization_code", "code_verifier": verifier,
        })
    resp.raise_for_status()
    return resp.json()


def verified_email(token: str, nonce: str) -> str:
    """The Gmail address that just consented, from Google's signed id_token (audience, expiry and nonce checked)."""
    s = get_settings()
    claims = id_token.verify_oauth2_token(token, google_requests.Request(), s.google_client_id, clock_skew_in_seconds=10)
    if not secrets.compare_digest(str(claims.get("nonce", "")), nonce):
        raise ValueError("bad nonce")
    if not claims.get("email_verified"):
        raise ValueError("email not verified")
    return claims["email"].lower()


def save_connection(email: str, refresh_token: str, user_id: int | None) -> None:
    with SessionLocal() as db:
        row = db.get(GmailSender, 1) or GmailSender(id=1)
        row.email, row.refresh_token_enc = email, mfa.encrypt(refresh_token)
        row.connected_at, row.connected_by = datetime.now(timezone.utc), user_id
        db.add(row)
        db.commit()
    _cache.update(token="", exp=0.0)


def status() -> dict:
    with SessionLocal() as db:
        row = db.get(GmailSender, 1)
        return {"connected": row is not None, "email": row.email if row else None,
                "connected_at": row.connected_at.isoformat() if row and row.connected_at else None}


def connected() -> bool:
    with SessionLocal() as db:
        return db.get(GmailSender, 1) is not None


def disconnect() -> None:
    """Forgets the account and, best effort, tells Google to revoke the permission."""
    with SessionLocal() as db:
        row = db.get(GmailSender, 1)
        token = None
        if row is not None:
            try:
                token = mfa.decrypt(row.refresh_token_enc)
            except Exception:  # an unreadable token is simply dropped
                token = None
            db.delete(row)
            db.commit()
    _cache.update(token="", exp=0.0)
    if token:
        try:
            httpx.post(REVOKE_URL, data={"token": token}, timeout=10)
        except httpx.HTTPError:
            pass


# ---------------------------------------------------------------- sending
_lock = threading.Lock()
_cache = {"token": "", "exp": 0.0}  # the short-lived access token, memory only


def _refresh_token_and_email() -> tuple[str, str]:
    with SessionLocal() as db:
        row = db.get(GmailSender, 1)
        if row is None:
            raise GmailError("No Gmail account is connected.", "No Gmail account is connected. Open Admin -> Email check and click Connect Gmail.")
        try:
            return mfa.decrypt(row.refresh_token_enc), row.email
        except Exception as exc:
            raise GmailError("Saved Gmail permission unreadable.", "The saved Gmail permission cannot be decrypted (was ENCRYPTION_KEY changed?). Disconnect and connect Gmail again.") from exc


def _google_reason(resp: httpx.Response) -> str:
    try:
        body = resp.json()
        err = body.get("error")
        if isinstance(err, dict):
            return f"{err.get('status', '')} {err.get('message', '')}".strip()
        return f"{err or ''} {body.get('error_description', '')}".strip()
    except ValueError:
        return resp.text[:200]


def _access_token(refresh_token: str, force: bool = False) -> str:
    with _lock:
        if not force and _cache["token"] and time.monotonic() < _cache["exp"]:
            return _cache["token"]
        s = get_settings()
        try:
            resp = httpx.post(TOKEN_URL, data={
                "client_id": s.google_client_id, "client_secret": s.google_client_secret,
                "refresh_token": refresh_token, "grant_type": "refresh_token",
            }, timeout=15)
        except httpx.HTTPError as exc:
            raise GmailError("Could not reach Google.", f"Could not reach Google: {type(exc).__name__}: {exc}"[:300]) from exc
        if resp.status_code >= 400:
            reason = _google_reason(resp)
            if "invalid_grant" in reason:
                raise GmailError("Gmail permission expired.", "Google says the saved Gmail permission is no longer valid (invalid_grant). "
                                 "Reconnect Gmail in Admin -> Email check. (If the Google app is still in Testing mode, permissions expire after 7 days - publish the app.)")
            raise GmailError("Google refused the token request.", f"Google refused it: HTTP {resp.status_code} {reason}"[:300])
        data = resp.json()
        _cache.update(token=data["access_token"], exp=time.monotonic() + max(60, int(data.get("expires_in", 3600)) - 120))
        return _cache["token"]


def send(to: str, subject: str, text: str, html: str | None = None, headers: dict[str, str] | None = None) -> str:
    """Sends one email as the connected Gmail account. Returns a short note for the admin's test email."""
    refresh_token, sender = _refresh_token_and_email()
    msg = EmailMessage()
    msg["From"] = formataddr((get_settings().app_name, sender))  # Gmail only lets us send as the account itself
    msg["To"] = to  # EmailMessage rejects CR/LF in headers, so no header injection
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain=sender.rsplit("@", 1)[-1])
    for name, value in (headers or {}).items():
        msg[name] = value
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    for attempt in (1, 2):
        token = _access_token(refresh_token, force=attempt == 2)
        try:
            resp = httpx.post(SEND_URL, json={"raw": raw}, headers={"Authorization": f"Bearer {token}"}, timeout=20)
        except httpx.HTTPError as exc:
            raise GmailError("Could not reach Gmail.", f"Could not reach Gmail: {type(exc).__name__}: {exc}"[:300]) from exc
        if resp.status_code == 401 and attempt == 1:
            continue  # the cached access token had just expired: get a fresh one and try once more
        if resp.status_code >= 300:
            reason = _google_reason(resp)
            log.error("Gmail API refused the email: HTTP %s %s", resp.status_code, reason)
            hint = ""
            if "has not been used" in reason or "is disabled" in reason or "accessNotConfigured" in reason:
                hint = " Enable the Gmail API: Google Cloud -> APIs & Services -> Library -> Gmail API -> Enable."
            elif resp.status_code == 403:
                hint = " The permission may lack the 'send email' scope - disconnect and connect Gmail again."
            raise GmailError("Gmail refused the email.", f"Gmail refused it: HTTP {resp.status_code} {reason}.{hint}"[:400])
        try:
            return f"Gmail accepted it (message id {resp.json().get('id', '?')}) and sent it as {sender}"
        except ValueError:
            return f"Gmail accepted it and sent it as {sender}"
    raise GmailError("Gmail refused the email.", "Gmail kept refusing the access token.")
