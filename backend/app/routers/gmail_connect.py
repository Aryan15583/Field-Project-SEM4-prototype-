"""Admin: connect (and disconnect) the Gmail account that sends sign-in emails. See services/gmail_sender.py and deploy/GMAIL.md."""
import hmac
import logging
from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import User
from ..security import tokens
from ..security.deps import audit, is_owner, require_admin
from ..security.ratelimit import limit
from ..services import gmail_sender

log = logging.getLogger("codeingo.gmail")
router = APIRouter(prefix="/api/admin/gmail", tags=["admin"])

COOKIE = "cg_gmail"


def _owner(user: User = Depends(require_admin)) -> User:
    # The account that sends the sign-in emails is a site-wide choice, so only the owner (ADMIN_EMAILS) may change it.
    if not is_owner(user):
        raise HTTPException(403, "Only the site owner can change the email sender.")
    return user


@router.get("/status")
def status(user: User = Depends(require_admin)):
    s = get_settings()
    return {**gmail_sender.status(), "enabled": s.gmail_api_enabled, "configured": bool(s.google_client_id and s.google_client_secret),
            "redirect_uri": s.gmail_callback_url, "owner": is_owner(user)}


@router.post("/connect", dependencies=[Depends(limit("gmail_connect", 10))])
def connect(response: Response, user: User = Depends(_owner)):
    s = get_settings()
    if not (s.google_client_id and s.google_client_secret):
        raise HTTPException(503, "Google OAuth is not configured (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET).")
    flow = gmail_sender.new_flow()
    signed = jwt.encode(
        {"typ": "gmail", "state": flow["state"], "nonce": flow["nonce"], "verifier": flow["verifier"], "uid": user.id,
         "exp": int(datetime.now(timezone.utc).timestamp()) + 600},
        s.secret_key, algorithm=tokens.ALGORITHM,
    )
    # Lax: the cookie must come back on Google's redirect to us (the session cookies are Strict, so they won't - which is
    # why the signed state carries the admin's id).
    response.set_cookie(COOKIE, signed, max_age=600, httponly=True, secure=s.cookie_secure, samesite="lax", path="/api/admin/gmail")
    return {"url": gmail_sender.authorization_url(flow)}


@router.get("/callback", dependencies=[Depends(limit("gmail_callback", 20))])
async def callback(request: Request, code: str = "", state: str = "", error: str = "", db: Session = Depends(get_db)):
    s = get_settings()
    back = lambda result: _redirect(s, result)  # noqa: E731
    if error:  # e.g. the person pressed "Cancel" on Google's page
        log.info("gmail connect cancelled: %s", error)
        return back("cancelled")
    try:
        flow = jwt.decode(request.cookies.get(COOKIE, ""), s.secret_key, algorithms=[tokens.ALGORITHM])
        if flow.get("typ") != "gmail" or not code or len(code) > 512 or not state:
            raise ValueError("missing params")
        if not hmac.compare_digest(str(flow["state"]).encode(), state.encode()):
            raise ValueError("state mismatch")  # CSRF protection for the OAuth flow
        user = db.get(User, int(flow["uid"]))
        if user is None or not user.is_active or user.role != "admin" or not is_owner(user):
            raise ValueError("not the owner")
        data = await gmail_sender.exchange_code(code, flow["verifier"])
        refresh = data.get("refresh_token")
        if not refresh:
            raise ValueError("Google sent no refresh token (the app may have been connected before: remove its access at myaccount.google.com/permissions and try again)")
        scopes = str(data.get("scope", ""))
        if "gmail.send" not in scopes:
            raise ValueError("the 'send email' permission was not granted")
        email = gmail_sender.verified_email(data["id_token"], flow["nonce"])
    except Exception as exc:  # never leak details to the browser; the admin sees "failed" and the log has the reason
        log.warning("gmail connect failed: %s", exc)
        audit(db, request, "gmail_connect_failed", detail=str(exc)[:200])
        db.commit()
        return back("failed")
    gmail_sender.save_connection(email, refresh, user.id)
    audit(db, request, "gmail_connected", user.id, email)
    db.commit()
    return back("connected")


@router.post("/disconnect", dependencies=[Depends(limit("gmail_connect", 10))])
def disconnect(request: Request, user: User = Depends(_owner), db: Session = Depends(get_db)):
    gmail_sender.disconnect()
    audit(db, request, "gmail_disconnected", user.id)
    db.commit()
    return {"ok": True}


def _redirect(s, result: str) -> RedirectResponse:
    resp = RedirectResponse(f"{s.public_url.rstrip('/')}/admin?gmail={result}", status_code=302)
    resp.delete_cookie(COOKIE, path="/api/admin/gmail")
    return resp
