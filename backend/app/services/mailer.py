"""Outgoing email over SMTP (TLS required). Used for sign-in codes and streak reminders."""
import json
import logging
from html import escape
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import make_msgid, parseaddr

import httpx

from ..config import get_settings
from . import gmail_sender

log = logging.getLogger("codeingo.mail")


def brand_html() -> str:
    """The app's logo and name, for the top of every email. The logo is the app icon served by the website itself, so it
    always matches the app. (The round picture Gmail shows NEXT to a message is the sending Google account's own profile
    photo - that one is set in that Google account, not in the email.)"""
    s = get_settings()
    logo = f"{s.public_url.rstrip('/')}/icons/icon-192.png?v=3"
    return (
        f'<img src="{escape(logo)}" width="44" height="44" alt="{escape(s.app_name)}" '
        'style="display:inline-block;vertical-align:middle;border:0;border-radius:12px">'
        f'<span style="display:inline-block;vertical-align:middle;margin-left:10px;font-size:22px;font-weight:800;color:#1d4ed8">{escape(s.app_name)}</span>'
    )


class MailError(Exception):
    """Sending failed. `detail` is the provider's own reason (shown only to admins, never to learners)."""

    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.detail = detail


def send(to: str, subject: str, text: str, html: str | None = None, headers: dict[str, str] | None = None) -> str | None:
    """Sends one email. Returns a short note about how the provider accepted it (Brevo: the message id), or None."""
    s = get_settings()
    use_gmail = s.gmail_api_enabled and gmail_sender.connected()
    if not (s.smtp_host or s.brevo_api_key or use_gmail):
        if s.is_production:
            raise MailError(
                "email is not configured",
                "Gmail sending is on but no Gmail account is connected yet (Admin -> Email check -> Connect Gmail)."
                if s.gmail_api_enabled else "Neither GMAIL_API_ENABLED, BREVO_API_KEY nor SMTP_HOST is set on the server.",
            )
        # Development only: no mail server, so show the message in the API console instead.
        log.warning("EMAIL (dev, not sent) to=%s subject=%r\n%s", to, subject, text)
        if s.mail_outbox_file:
            with open(s.mail_outbox_file, "a", encoding="utf-8") as f:
                f.write(json.dumps({"to": to, "subject": subject, "text": text}) + "\n")
        return

    if use_gmail:  # delivered by Google itself: works for @gmail.com senders, which mail services cannot send as
        try:
            return gmail_sender.send(to, subject, text, html, headers)
        except gmail_sender.GmailError as exc:
            log.error("sending email via Gmail failed: %s", exc.detail)
            raise MailError("could not send email", exc.detail) from exc

    if s.brevo_api_key:
        return _send_brevo(to, subject, text, html, headers)

    sender = s.smtp_from or s.smtp_username
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to  # EmailMessage rejects CR/LF in headers, so no header injection
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain=sender.rsplit("@", 1)[-1].strip(">") or None)
    for name, value in (headers or {}).items():
        msg[name] = value
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")

    ctx = ssl.create_default_context()  # verifies the server certificate and hostname
    try:
        if s.smtp_security == "ssl":
            server = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=s.smtp_timeout_seconds, context=ctx)
        else:
            server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=s.smtp_timeout_seconds)
        with server:
            if s.smtp_security != "ssl":
                server.starttls(context=ctx)  # never send credentials or codes in clear text
            if s.smtp_username:
                server.login(s.smtp_username, s.smtp_password)
            server.send_message(msg)
    except (OSError, smtplib.SMTPException) as exc:
        log.error("sending email failed: %s", exc)
        raise MailError("could not send email", f"{type(exc).__name__}: {exc}"[:300]) from exc
    return "accepted by the SMTP server"


def _send_brevo(to: str, subject: str, text: str, html: str | None, headers: dict[str, str] | None) -> str | None:
    """Sends through Brevo's HTTPS API (port 443, so it works where SMTP ports are blocked)."""
    s = get_settings()
    name, address = parseaddr(s.mail_from or s.smtp_from)
    if not address:
        raise MailError("MAIL_FROM is not set", "MAIL_FROM (the sender address) is empty on the server.")
    body: dict = {
        "sender": {"email": address, **({"name": name} if name else {})},
        "to": [{"email": to}],
        "subject": subject,
        "textContent": text,
    }
    if html:
        body["htmlContent"] = html
    if headers:
        body["headers"] = headers
    try:
        resp = httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            json=body,
            headers={"api-key": s.brevo_api_key, "accept": "application/json"},
            timeout=s.smtp_timeout_seconds,
        )
    except httpx.HTTPError as exc:
        log.error("sending email via Brevo failed: %s", exc)
        raise MailError("could not send email", f"Could not reach Brevo: {type(exc).__name__}: {exc}"[:300]) from exc
    if resp.status_code >= 300:
        log.error("Brevo rejected the email: HTTP %s %s", resp.status_code, resp.text[:300])
        raise MailError("could not send email", f"Brevo refused it: HTTP {resp.status_code} {resp.text[:250]}")
    try:  # the message id is only a nicety for the admin's test email - never let reading it break a send
        return f"Brevo accepted it (message id {resp.json().get('messageId', '?')})"
    except (ValueError, AttributeError):
        return "Brevo accepted it"
