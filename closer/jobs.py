"""Scheduled jobs - the agent's daily routine.

    every 5 min   answer any queued replies (quiet hours, retries)
    every 5 min   read new LinkedIn replies (also without the webhook) -> AI answers, owner gets an email
    every 30 min  notice accepted connection requests (works without the webhook)
    every 15 min  send connection requests / first messages (spread through the day, or within
                  OUTREACH_HOURS hours after work starts)
    every hour    follow-ups and check-ins
    every hour    build any Day-1 Buyer List that was ordered ($47 add-on)
    3x a day      find + score new leads, until today's invitations are covered
    every Monday  weekly report email
    every hour    daily report for script-flow clients at 20:00 their time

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
        except Exception as e:  # noqa: BLE001 - one client's problem must not stop the others
            log.exception("Job %s failed for client %s", fn_name, client_id)
            engine.record_error(client_id, fn_name, e)


def _pending_buyer_list(client_id: int) -> bool:
    from .db import session_scope
    from .models import Client

    with session_scope() as session:
        c = session.get(Client, client_id)
        return bool(c and c.buyer_list_ordered and c.buyer_list_done_at is None)


def daily_lead_finding(engine: Engine):
    """Clients who bought the Day-1 Buyer List get it built first; everyone else gets the daily search."""
    for client_id in engine.active_client_ids():
        try:
            if _pending_buyer_list(client_id):
                engine.build_buyer_list(client_id)
            else:
                engine.fill_leads(client_id, max_rounds=2)  # enough new leads for today's invitations
        except Exception as e:  # noqa: BLE001
            log.exception("Lead finding failed for client %s", client_id)
            engine.record_error(client_id, "find_leads", e)


def pending_buyer_lists(engine: Engine):
    """Hourly: build Buyer Lists for clients who just went live, so they don't wait until tomorrow."""
    for client_id in engine.active_client_ids():
        if _pending_buyer_list(client_id):
            try:
                engine.build_buyer_list(client_id)
            except Exception as e:  # noqa: BLE001
                log.exception("Buyer list failed for client %s", client_id)
                engine.record_error(client_id, "build_buyer_list", e)


def scheduled_outreach(engine: Engine):
    """Every 15 minutes: each client sends its share. With OUTREACH_HOURS=N the day's quota (that client's own
    invite + message caps) is reached within about N hours; otherwise it is spread over the working day."""
    from . import safety
    from .db import session_scope
    from .models import Client

    s = get_settings()
    hours = s.outreach_hours if s.outreach_hours > 0 else max(1, s.work_end_hour - s.work_start_hour)
    runs = hours * 4
    for client_id in engine.active_client_ids():
        with session_scope() as session:
            c = session.get(Client, client_id)
            per_run = math.ceil((safety.invite_cap(c) + safety.message_cap(c)) / runs) if c else 0
        try:
            engine.send_outreach(client_id, max_sends=per_run)
        except Exception as e:  # noqa: BLE001
            log.exception("send_outreach failed for client %s", client_id)
            engine.record_error(client_id, "send_outreach", e)


def build_scheduler(engine: Engine | None = None) -> BackgroundScheduler:
    engine = engine or Engine()
    sched = BackgroundScheduler(timezone="UTC", job_defaults={"coalesce": True, "max_instances": 1})
    sched.add_job(engine.process_pending_replies, "interval", minutes=5, id="pending_replies")
    # New replies on LinkedIn (works without the Unipile webhook): answer them + email the owner
    sched.add_job(_for_each_client, "interval", minutes=5, args=[engine, "check_replies"], id="check_replies")
    # Accepted invitations, also without the Unipile webhook (one API call per client)
    sched.add_job(_for_each_client, "cron", minute="3,33", args=[engine, "check_accepted"], id="check_accepted")
    sched.add_job(scheduled_outreach, "cron", minute="7,22,37,52", args=[engine], id="outreach")
    sched.add_job(_for_each_client, "cron", minute=37, args=[engine, "run_followups"], id="followups")
    # Three short searches a day (07:13, 11:13, 14:13 Bucharest in winter) instead of one long one: fewer LinkedIn
    # "slow down" answers, and a day that started with few good leads gets topped up. Each run does nothing
    # when enough good leads are already waiting.
    sched.add_job(daily_lead_finding, "cron", hour="5,9,12", minute=13, args=[engine], id="find_leads")
    # A client who just went live with a Buyer List order shouldn't wait until tomorrow morning
    sched.add_job(pending_buyer_lists, "cron", minute=23, args=[engine], id="buyer_lists")
    # Is each client's LinkedIn still connected / connected again? (works without the Unipile webhook)
    sched.add_job(_for_each_client, "cron", minute=1, args=[engine, "refresh_linkedin_status"], id="linkedin_status")
    sched.add_job(_for_each_client, "cron", day_of_week="mon", hour=7, minute=3, args=[engine, "weekly_report"],
                  id="weekly_report")
    # Script-flow clients: daily numbers at 20:00 their time (checked every hour)
    sched.add_job(engine.daily_reports_due, "cron", minute=2, id="daily_reports")
    return sched
