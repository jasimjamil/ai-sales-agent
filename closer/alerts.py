"""Alerts for DCL (and clients): LinkedIn disconnected, jobs failing.

Each alert has a key; the same key is sent at most once every `every_hours`, so a problem that
repeats every 5 minutes doesn't flood anyone's inbox. Without RESEND_API_KEY alerts are only logged.
"""

import logging
from datetime import timedelta

import httpx
from sqlalchemy import select

from .config import get_settings
from .db import session_scope, utcnow
from .models import Alert

log = logging.getLogger(__name__)


def _should_send(key: str, every_hours: float) -> bool:
    with session_scope() as session:
        alert = session.execute(select(Alert).where(Alert.key == key)).scalar_one_or_none()
        now = utcnow()
        if alert is None:
            session.add(Alert(key=key[:300], last_sent_at=now, count=1))
            return True
        alert.count += 1
        if now - alert.last_sent_at >= timedelta(hours=every_hours):
            alert.last_sent_at = now
            return True
        return False


def send_email(to: list[str], subject: str, text: str) -> bool:
    s = get_settings()
    to = [t for t in to if t]
    if not to:
        return False
    if not s.resend_api_key:
        log.warning("[ALERT not emailed - RESEND_API_KEY missing] to=%s | %s | %s", to, subject, text)
        return False
    try:
        httpx.post("https://api.resend.com/emails", timeout=30,
                   headers={"Authorization": f"Bearer {s.resend_api_key}"},
                   json={"from": s.report_from_email, "to": to, "subject": subject, "text": text}).raise_for_status()
        return True
    except httpx.HTTPError as e:
        log.warning("Alert email failed: %s", e)
        return False


def notify(key: str, subject: str, text: str, client_email: str = "", every_hours: float = 6) -> bool:
    """Alert DCL (ALERT_EMAIL) and optionally the client. Returns True if it was sent now."""
    log.warning("ALERT %s: %s - %s", key, subject, text)
    if not _should_send(key, every_hours):
        return False
    send_email([get_settings().alert_email], subject, text)
    if client_email:
        send_email([client_email], subject, text)  # separate email, so clients never see DCL's address list
    return True
