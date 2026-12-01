"""LinkedIn safety rules. These are enforced in code, never left to the AI.

- daily caps per LinkedIn account (invites, cold messages, replies)
- working hours / quiet hours in the client's own timezone
- human-like random delays
- opt-out detection ("stop", "not interested", "unsubscribe", ...)
"""

import random
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select

from .config import get_settings
from .models import Client, Message

COLD_KINDS = ("opener", "followup", "nudge")
REPLY_KINDS = ("reply", "manual", "video")

# Strong "stop" signals: the lead is closed immediately, without asking the AI.
# Softer answers ("not interested", "no thanks") are classified by the AI.
OPT_OUT_PATTERNS = [
    r"^\s*stop\s*[.!]*\s*$",
    r"\bunsubscribe\b",
    r"\bremove me\b",
    r"\bdon'?t (message|contact|text|dm|spam) me\b",
    r"\bdo not (message|contact|text|dm|spam) me\b",
    r"\bstop (messaging|contacting|texting|spamming) me\b",
    r"\bleave me alone\b",
    r"\breport(ing)? you\b",
]
_opt_out_re = re.compile("|".join(OPT_OUT_PATTERNS), re.IGNORECASE)


def looks_like_opt_out(text: str) -> bool:
    """Fast keyword check. The AI also classifies intent; either one stops the lead."""
    return bool(_opt_out_re.search(text or ""))


def local_now(client: Client, now_utc: datetime | None = None) -> datetime:
    now_utc = now_utc or datetime.now(timezone.utc)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)
    try:
        tz = ZoneInfo(client.timezone or "UTC")
    except Exception:
        tz = ZoneInfo("UTC")
    return now_utc.astimezone(tz)


def in_working_hours(client: Client, now_utc: datetime | None = None) -> bool:
    """Cold outreach (openers, invites, follow-ups) only during business hours."""
    s = get_settings()
    if s.ignore_hours:
        return True
    now = local_now(client, now_utc)
    return now.weekday() in s.work_day_list and s.work_start_hour <= now.hour < s.work_end_hour


def in_quiet_hours(client: Client, now_utc: datetime | None = None) -> bool:
    """With REPLY_24_7 (default) replies always go out. Otherwise they wait at night."""
    s = get_settings()
    if s.ignore_hours or s.reply_24_7:
        return False
    h = local_now(client, now_utc).hour
    if s.quiet_start_hour > s.quiet_end_hour:  # e.g. 23 -> 7 wraps midnight
        return h >= s.quiet_start_hour or h < s.quiet_end_hour
    return s.quiet_start_hour <= h < s.quiet_end_hour


def start_of_local_day_utc(client: Client, now_utc: datetime | None = None) -> datetime:
    return _start_of_local_day_utc(client, now_utc)


def _start_of_local_day_utc(client: Client, now_utc: datetime | None = None) -> datetime:
    now = local_now(client, now_utc)
    start_local = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return start_local.astimezone(timezone.utc).replace(tzinfo=None)


def sent_today(session, client: Client, kinds: tuple[str, ...], now_utc: datetime | None = None) -> int:
    since = _start_of_local_day_utc(client, now_utc)
    q = select(func.count(Message.id)).where(
        Message.client_id == client.id,
        Message.direction == "out",
        Message.kind.in_(kinds),
        Message.created_at >= since,
    )
    return session.execute(q).scalar_one()


def warmup_day(client: Client, now_utc: datetime | None = None) -> int | None:
    """Days since the LinkedIn account started working for us (None = not started)."""
    start = client.linkedin_connected_at or client.live_since
    if start is None:
        return None
    now = (now_utc or datetime.now(timezone.utc)).replace(tzinfo=None)
    return max(0, (now - start).days)


def warmup_length(client: Client) -> int:
    """Warm-up days for this client (its own setting, else WARMUP_DAYS)."""
    return client.warmup_days if client.warmup_days is not None else get_settings().warmup_days


def _warmed_up(full: int, start: int, client: Client) -> int:
    """New LinkedIn accounts start low and rise in a straight line to the full cap over WARMUP_DAYS.
    Sudden jumps in activity are what get accounts restricted."""
    days = warmup_length(client)
    day = warmup_day(client)
    if day is None or days <= 0 or day >= days:
        return full
    start = min(start, full)
    return start + int((full - start) * day / days)


def invite_cap(client: Client) -> int:
    s = get_settings()
    return _warmed_up(client.daily_invite_cap or s.daily_invite_cap, s.warmup_start_invites, client)


def message_cap(client: Client) -> int:
    s = get_settings()
    return _warmed_up(client.daily_message_cap or s.daily_message_cap, s.warmup_start_messages, client)


def invites_last_7_days(session, client: Client, now_utc: datetime | None = None) -> int:
    since = (now_utc or datetime.now(timezone.utc)).replace(tzinfo=None) - timedelta(days=7)
    return session.execute(select(func.count(Message.id)).where(
        Message.client_id == client.id, Message.direction == "out", Message.kind == "invite",
        Message.created_at >= since)).scalar_one()


def remaining_invites(session, client: Client, now_utc=None) -> int:
    today = invite_cap(client) - sent_today(session, client, ("invite",), now_utc)
    week = get_settings().weekly_invite_cap - invites_last_7_days(session, client, now_utc)
    return max(0, min(today, week))


def remaining_cold_messages(session, client: Client, now_utc=None) -> int:
    return max(0, message_cap(client) - sent_today(session, client, COLD_KINDS, now_utc))


def remaining_replies(session, client: Client, now_utc=None) -> int:
    return max(0, get_settings().daily_reply_cap - sent_today(session, client, REPLY_KINDS, now_utc))


def human_reply_delay() -> float:
    """Seconds to wait before answering, so replies arrive in under a minute but not instantly."""
    s = get_settings()
    return random.uniform(s.reply_delay_min_seconds, s.reply_delay_max_seconds)


def pause_between_sends() -> float:
    """Seconds between two cold sends in the same batch."""
    return random.uniform(45, 180)


def days_since(dt: datetime | None, now_utc: datetime | None = None) -> float:
    if dt is None:
        return 0.0
    now = (now_utc or datetime.now(timezone.utc)).replace(tzinfo=None)
    return (now - dt) / timedelta(days=1)
