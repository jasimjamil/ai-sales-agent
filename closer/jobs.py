"""Scheduled jobs - the agent's daily routine.

    every 5 min   answer any queued replies (quiet hours, retries)
    every hour    send first messages / connection requests (spread through the day)
    every hour    follow-ups and check-ins
    every day     find + score new leads
    every Monday  weekly report email

Run ONE copy of the server (one worker), otherwise jobs run twice.
"""

import logging
import math

from apscheduler.schedulers.background import BackgroundScheduler

from .config import get_settings
from .engine import Engine

log = logging.getLogger(__name__)


def _for_each_client(engine: Engine, fn_name: str, **kwargs):
    for client_id in engine.active_client_ids():
        try:
            getattr(engine, fn_name)(client_id, **kwargs)
        except Exception:  # noqa: BLE001 - one client's problem must not stop the others
            log.exception("Job %s failed for client %s", fn_name, client_id)


def outreach_per_hour() -> int:
    s = get_settings()
    hours = max(1, s.work_end_hour - s.work_start_hour)
    return math.ceil((s.daily_invite_cap + s.daily_message_cap) / hours)


def build_scheduler(engine: Engine | None = None) -> BackgroundScheduler:
    engine = engine or Engine()
    sched = BackgroundScheduler(timezone="UTC", job_defaults={"coalesce": True, "max_instances": 1})
    sched.add_job(engine.process_pending_replies, "interval", minutes=5, id="pending_replies")
    sched.add_job(_for_each_client, "cron", minute=7, args=[engine, "send_outreach"],
                  kwargs={"max_sends": outreach_per_hour()}, id="outreach")
    sched.add_job(_for_each_client, "cron", minute=37, args=[engine, "run_followups"], id="followups")
    sched.add_job(_for_each_client, "cron", hour=5, minute=13, args=[engine, "find_leads"], id="find_leads")
    sched.add_job(_for_each_client, "cron", day_of_week="mon", hour=7, minute=3, args=[engine, "weekly_report"],
                  id="weekly_report")
    return sched
