"""The sales engine: everything the AI agent does, step by step.

    find_leads        search LinkedIn -> Claude scores profiles -> save good ones (+ GHL contact)
    send_outreach     first message (or connection request) to the best new leads, within daily caps
    handle_inbound    a lead replied -> save it -> answer in ~20-55 seconds
    respond_to_lead   Claude decides the answer, we send it, update status + GHL
    handle_accepted   a connection request was accepted
    run_followups     day 2/4/7/10/14 follow-ups, warm nudges, closing stale leads
    weekly_report     numbers for the last 7 days -> email to the client
    record_click      someone opened the checkout link

The engine never decides safety rules itself - those live in safety.py.
"""

import logging
import time
from dataclasses import dataclass
from datetime import timedelta

import httpx
from sqlalchemy import func, select

from . import safety
from .brain import BrainError, get_brain
from .config import get_settings
from .crm import GHLClient, safe
from .db import session_scope, utcnow
from .linkedin import LinkedInError, UnipileClient
from .models import (
    ACTIVE_CONVERSATION,
    CLOSED,
    CONTACTED,
    DISQUALIFIED,
    INTERESTED,
    INVITED,
    LINK_SENT,
    LOST,
    NEW,
    OPTED_OUT,
    REPLIED,
    WON,
    Client,
    Lead,
    Message,
    Report,
)
from .prompts import CHECKOUT_PLACEHOLDER

log = logging.getLogger(__name__)

# Higher number = further down the pipeline. Status never moves backwards automatically.
STAGE_RANK = {NEW: 0, INVITED: 1, CONTACTED: 2, REPLIED: 3, INTERESTED: 4, LINK_SENT: 5, WON: 6}


@dataclass
class InboundMessage:
    account_id: str
    chat_id: str
    sender_provider_id: str
    text: str
    message_id: str = ""
    sender_name: str = ""
    from_self: bool = False


class Engine:
    def __init__(self, brain=None, linkedin=None, crm_factory=None, sleep=time.sleep):
        self.brain = brain or get_brain()
        self.li = linkedin or UnipileClient()
        self.crm_factory = crm_factory or GHLClient
        self.sleep = sleep
        self.settings = get_settings()

    # ------------------------------------------------------------------ helpers
    def tracking_link(self, lead: Lead) -> str:
        return f"{self.settings.public_base_url.rstrip('/')}/go/{lead.token}"

    def fill_link(self, text: str, lead: Lead, force: bool = False) -> str:
        link = self.tracking_link(lead)
        if CHECKOUT_PLACEHOLDER in text:
            return text.replace(CHECKOUT_PLACEHOLDER, link)
        if force:
            return f"{text.rstrip()}\n{link}"
        return text

    def _set_status(self, session, lead: Lead, status: str, crm: GHLClient, force: bool = False):
        """Move a lead forward (never backwards unless force=True) and mirror it in GHL."""
        if lead.status == status:
            return
        if not force and status in STAGE_RANK and lead.status in STAGE_RANK:
            if STAGE_RANK[status] < STAGE_RANK[lead.status]:
                return
        lead.status = status
        safe(crm.move_stage, lead)

    def _record(self, session, lead: Lead, direction: str, kind: str, text: str, external_id: str | None = None):
        msg = Message(lead_id=lead.id, client_id=lead.client_id, direction=direction, kind=kind,
                      text=text, external_id=external_id or None)
        session.add(msg)
        if direction == "out":
            lead.last_outbound_at = utcnow()
        elif direction == "in":
            lead.last_inbound_at = utcnow()
        session.flush()
        return msg

    def _send_chat(self, client: Client, lead: Lead, text: str):
        """Send into the existing chat, or open a new chat with a 1st-degree connection."""
        if lead.chat_id:
            self.li.send_message(client.unipile_account_id, lead.chat_id, text)
        else:
            lead.chat_id = self.li.start_chat(client.unipile_account_id, lead.provider_id, text)

    # --------------------------------------------------------------- 1. find leads
    def find_leads(self, client_id: int) -> dict:
        s = self.settings
        stats = {"found": 0, "new": 0, "qualified": 0}
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client or not client.active:
                return stats
            crm = self.crm_factory(client)

            # Gather candidate profiles from keyword searches and topic posts
            candidates: dict[str, dict] = {}
            for kw in [k.strip() for k in client.search_keywords.split(",") if k.strip()]:
                try:
                    for p in self.li.search_people(client.unipile_account_id, kw, limit=25):
                        candidates.setdefault(p["id"], p)
                except LinkedInError as e:
                    log.warning("Search '%s' failed for client %s: %s", kw, client.id, e)
            for url in [u.strip() for u in client.topic_post_urls.split(",") if u.strip()]:
                try:
                    for p in self.li.post_engagers(client.unipile_account_id, url):
                        candidates.setdefault(p["id"], p)
                except LinkedInError as e:
                    log.warning("Post engagers failed for %s: %s", url, e)
            stats["found"] = len(candidates)

            # Skip people we already know, and the client themself
            known = set(session.execute(
                select(Lead.provider_id).where(Lead.client_id == client.id)
            ).scalars())
            fresh = [p for pid, p in candidates.items()
                     if pid not in known and pid != client.linkedin_provider_id][: s.leads_to_score_per_day]
            stats["new"] = len(fresh)

            # Claude scores them in batches of 20 (one API call per batch)
            for i in range(0, len(fresh), 20):
                batch = fresh[i:i + 20]
                try:
                    scores = self.brain.score_leads(client, batch)
                except BrainError as e:
                    log.warning("Scoring failed: %s", e)
                    continue
                for p in batch:
                    sc = scores.get(p["id"])
                    score = sc.score if sc else 0
                    lead = Lead(
                        client_id=client.id, provider_id=p["id"], public_identifier=p.get("public_identifier", ""),
                        name=p.get("name", ""), headline=p.get("headline", ""), location=p.get("location", ""),
                        profile_url=p.get("profile_url", ""), source=p.get("source", ""),
                        is_connected=bool(p.get("is_connected")), score=score,
                        score_reason=sc.reason if sc else "not scored",
                        status=NEW if score >= s.min_lead_score else DISQUALIFIED,
                    )
                    session.add(lead)
                    session.flush()
                    if lead.status == NEW:
                        stats["qualified"] += 1
                        safe(crm.ensure_contact, lead)
        log.info("find_leads client=%s %s", client_id, stats)
        return stats

    # ------------------------------------------------------------ 2. first contact
    def send_outreach(self, client_id: int, max_sends: int | None = None, pace: bool = True) -> int:
        sent = 0
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client or not client.active or not safety.in_working_hours(client):
                return 0
            crm = self.crm_factory(client)

            # a) connections accepted after a plain invite -> they still need the opener
            accepted = session.execute(
                select(Lead).where(Lead.client_id == client.id, Lead.status == INVITED,
                                   Lead.is_connected.is_(True), Lead.first_contact_at.is_(None),
                                   Lead.paused.is_(False))
            ).scalars().all()
            # b) best new leads
            new_leads = session.execute(
                select(Lead).where(Lead.client_id == client.id, Lead.status == NEW, Lead.paused.is_(False))
                .order_by(Lead.score.desc(), Lead.id)
            ).scalars().all()

            for lead in accepted + new_leads:
                if max_sends is not None and sent >= max_sends:
                    break
                needs_invite = not lead.is_connected
                if needs_invite and safety.remaining_invites(session, client) <= 0:
                    continue
                if not needs_invite and safety.remaining_cold_messages(session, client) <= 0:
                    continue
                with_note = needs_invite and self.settings.invite_with_note
                try:
                    text = self.brain.write_opener(client, lead, as_invite_note=with_note) if (with_note or not needs_invite) else ""
                    if needs_invite:
                        self.li.send_invite(client.unipile_account_id, lead.provider_id, text[:300])
                        self._record(session, lead, "out", "invite", text[:300])
                        lead.status = INVITED
                        if with_note:
                            lead.first_contact_at = utcnow()
                    else:
                        self._send_chat(client, lead, text)
                        self._record(session, lead, "out", "opener", text)
                        lead.first_contact_at = utcnow()
                        self._set_status(session, lead, CONTACTED, crm)
                except (BrainError, LinkedInError) as e:
                    log.warning("Outreach to lead %s failed: %s", lead.id, e)
                    continue
                safe(crm.ensure_contact, lead)
                safe(crm.move_stage, lead)
                if text:
                    safe(crm.add_note, lead, f"AI sent first message:\n{text}")
                sent += 1
                session.commit()
                if pace and not self.settings.dry_run:
                    self.sleep(safety.pause_between_sends())
        log.info("send_outreach client=%s sent=%s", client_id, sent)
        return sent

    # ---------------------------------------------------------------- 3. replies
    def handle_inbound(self, msg: InboundMessage) -> tuple[int | None, int | None]:
        """Save an incoming LinkedIn message. Returns (lead_id, message_id) if the AI should answer."""
        with session_scope() as session:
            client = session.execute(
                select(Client).where(Client.unipile_account_id == msg.account_id)
            ).scalar_one_or_none()
            if not client or not client.active:
                return None, None

            lead = None
            if msg.chat_id:
                lead = session.execute(
                    select(Lead).where(Lead.client_id == client.id, Lead.chat_id == msg.chat_id)
                ).scalar_one_or_none()
            if lead is None and msg.sender_provider_id:
                lead = session.execute(
                    select(Lead).where(Lead.client_id == client.id, Lead.provider_id == msg.sender_provider_id)
                ).scalar_one_or_none()
            if lead is None:
                # Not one of our leads (the client's normal inbox) - the AI stays out of it.
                return None, None

            if msg.message_id and session.execute(
                select(Message.id).where(Message.external_id == msg.message_id)
            ).first():
                return None, None  # duplicate webhook

            crm = self.crm_factory(client)
            if msg.from_self or (client.linkedin_provider_id and msg.sender_provider_id == client.linkedin_provider_id):
                # Message sent from the client's account. If the AI didn't write it, the client took over.
                recent = session.execute(
                    select(Message).where(Message.lead_id == lead.id, Message.direction == "out",
                                          Message.created_at >= utcnow() - timedelta(minutes=15))
                ).scalars().all()
                if not any(m.text.strip() == msg.text.strip() for m in recent):
                    self._record(session, lead, "out", "manual", msg.text, msg.message_id)
                    lead.paused = True
                    safe(crm.add_note, lead, "Client replied manually on LinkedIn - AI paused for this lead.")
                return None, None

            if msg.chat_id and not lead.chat_id:
                lead.chat_id = msg.chat_id
            lead.is_connected = True
            saved = self._record(session, lead, "in", "inbound", msg.text, msg.message_id)
            lead.warm_nudges = 0
            self._set_status(session, lead, REPLIED, crm)
            safe(crm.add_note, lead, f"{lead.name} replied:\n{msg.text}")

            if safety.looks_like_opt_out(msg.text):
                self._set_status(session, lead, OPTED_OUT, crm, force=True)
                safe(crm.add_tags, lead, ["opted-out"])
                return None, None
            if lead.paused or lead.needs_human:
                return None, None
            lead.needs_reply = True
            return lead.id, saved.id

    def respond_to_lead(self, lead_id: int, trigger_message_id: int | None = None, delay: bool = True) -> str:
        """Ask Claude for the answer and send it. Returns what happened (for logs/tests)."""
        if delay:
            self.sleep(safety.human_reply_delay())
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead or not lead.needs_reply or lead.paused or lead.needs_human or lead.status in CLOSED:
                return "skipped"
            client = lead.client
            if trigger_message_id is not None:
                latest_in = session.execute(
                    select(func.max(Message.id)).where(Message.lead_id == lead.id, Message.direction == "in")
                ).scalar_one()
                if latest_in and latest_in != trigger_message_id:
                    return "superseded"  # a newer message arrived; that one's task will answer everything
            if safety.in_quiet_hours(client):
                return "queued_quiet_hours"  # stays needs_reply=True; picked up in the morning
            if safety.remaining_replies(session, client) <= 0:
                return "queued_cap"

            crm = self.crm_factory(client)
            try:
                decision = self.brain.decide_reply(client, lead)
            except BrainError as e:
                lead.needs_human = True
                lead.needs_reply = False
                safe(crm.add_tags, lead, ["needs-human"])
                safe(crm.add_note, lead, f"AI could not answer ({e}). Please reply personally.")
                return "escalated_error"

            if decision.needs_human or decision.intent == "asked_if_ai":
                lead.needs_human = True
                lead.needs_reply = False
                safe(crm.add_tags, lead, ["needs-human", "hot-lead"] if decision.intent == "interested" else ["needs-human"])
                safe(crm.add_note, lead, f"AI handed this conversation to you: {decision.human_reason or decision.intent}"
                                         + (f"\nSuggested reply: {decision.reply}" if decision.reply else ""))
                return "escalated"

            text = self.fill_link(decision.reply.strip(), lead, force=decision.include_checkout_link)
            if text:
                try:
                    self._send_chat(client, lead, text)
                except LinkedInError as e:
                    log.warning("Reply to lead %s failed: %s", lead.id, e)
                    return "send_failed"  # needs_reply stays True -> retried by the job
                self._record(session, lead, "out", "reply", text)
            lead.needs_reply = False

            if decision.intent == "opt_out":
                self._set_status(session, lead, OPTED_OUT, crm, force=True)
            elif decision.intent == "not_interested":
                self._set_status(session, lead, LOST, crm, force=True)
            elif decision.intent == "bought":
                self._set_status(session, lead, WON, crm)
            elif decision.include_checkout_link and self.tracking_link(lead) in text:
                self._set_status(session, lead, LINK_SENT, crm)
                safe(crm.add_tags, lead, ["hot-lead", "link-sent"])
            elif decision.intent == "interested":
                self._set_status(session, lead, INTERESTED, crm)
                safe(crm.add_tags, lead, ["hot-lead"])
            if text:
                safe(crm.add_note, lead, f"AI replied ({decision.intent}):\n{text}")
            return f"replied:{decision.intent}"

    def process_pending_replies(self) -> int:
        """Safety net: answer messages that were queued (quiet hours, caps, failed sends)."""
        with session_scope() as session:
            ids = session.execute(
                select(Lead.id).where(Lead.needs_reply.is_(True), Lead.paused.is_(False), Lead.needs_human.is_(False))
            ).scalars().all()
        done = 0
        for lead_id in ids:
            if self.respond_to_lead(lead_id, delay=False).startswith("replied"):
                done += 1
        return done

    # ------------------------------------------------------- 4. accepted invites
    def handle_accepted(self, account_id: str, provider_id: str) -> bool:
        with session_scope() as session:
            client = session.execute(select(Client).where(Client.unipile_account_id == account_id)).scalar_one_or_none()
            if not client:
                return False
            lead = session.execute(
                select(Lead).where(Lead.client_id == client.id, Lead.provider_id == provider_id)
            ).scalar_one_or_none()
            if not lead:
                return False
            lead.is_connected = True
            lead.connected_at = utcnow()
            crm = self.crm_factory(client)
            if lead.status == INVITED and lead.first_contact_at is not None:
                # The opener was in the invite note -> they've seen it; follow-ups continue in chat.
                self._set_status(session, lead, CONTACTED, crm)
            # Otherwise send_outreach() sends the opener during working hours.
            safe(crm.add_note, lead, "Accepted the LinkedIn connection request.")
            return True

    # ----------------------------------------------------------- 5. follow-ups
    def run_followups(self, client_id: int) -> dict:
        s = self.settings
        schedule = s.followup_schedule
        stats = {"followups": 0, "nudges": 0, "closed": 0}
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client or not client.active:
                return stats
            crm = self.crm_factory(client)
            working = safety.in_working_hours(client)

            # Close invites nobody accepted within 21 days
            for lead in session.execute(
                select(Lead).where(Lead.client_id == client.id, Lead.status == INVITED)
            ).scalars():
                started = lead.first_contact_at or lead.last_outbound_at
                if started and safety.days_since(started) >= 21:
                    self._set_status(session, lead, LOST, crm, force=True)
                    safe(crm.add_note, lead, "Connection request not accepted after 21 days - closed.")
                    stats["closed"] += 1

            if not working:
                return stats

            # Cold follow-ups: contacted, never replied
            cold = session.execute(
                select(Lead).where(Lead.client_id == client.id, Lead.status == CONTACTED,
                                   Lead.last_inbound_at.is_(None), Lead.paused.is_(False),
                                   Lead.needs_human.is_(False)).order_by(Lead.first_contact_at)
            ).scalars().all()
            for lead in cold:
                age = safety.days_since(lead.first_contact_at)
                if lead.followup_step >= len(schedule):
                    if age >= schedule[-1] + 3:
                        self._set_status(session, lead, LOST, crm, force=True)
                        safe(crm.add_note, lead, "No reply after the full 14-day sequence - closed.")
                        stats["closed"] += 1
                    continue
                due = age >= schedule[lead.followup_step] and safety.days_since(lead.last_outbound_at) >= 1
                if not due or safety.remaining_cold_messages(session, client) <= 0:
                    continue
                step = lead.followup_step + 1
                try:
                    text = self.brain.write_followup(client, lead, step, len(schedule), int(age))
                    text = self.fill_link(text, lead, force=(step == len(schedule)))
                    self._send_chat(client, lead, text)
                except (BrainError, LinkedInError) as e:
                    log.warning("Follow-up for lead %s failed: %s", lead.id, e)
                    continue
                self._record(session, lead, "out", "followup", text)
                lead.followup_step = step
                if self.tracking_link(lead) in text:
                    self._set_status(session, lead, LINK_SENT, crm)
                safe(crm.add_note, lead, f"AI follow-up {step}/{len(schedule)}:\n{text}")
                stats["followups"] += 1
                session.commit()

            # Warm nudges: they replied, we answered, then silence
            warm = session.execute(
                select(Lead).where(Lead.client_id == client.id, Lead.status.in_(ACTIVE_CONVERSATION),
                                   Lead.paused.is_(False), Lead.needs_human.is_(False),
                                   Lead.needs_reply.is_(False), Lead.warm_nudges < s.max_warm_nudges)
            ).scalars().all()
            for lead in warm:
                if not (lead.last_outbound_at and lead.last_inbound_at and lead.last_outbound_at > lead.last_inbound_at):
                    continue
                quiet_days = safety.days_since(lead.last_outbound_at)
                if quiet_days < s.warm_nudge_after_days * (lead.warm_nudges + 1):
                    continue
                if safety.remaining_cold_messages(session, client) <= 0:
                    break
                try:
                    text = self.fill_link(self.brain.write_nudge(client, lead, int(quiet_days)), lead)
                    self._send_chat(client, lead, text)
                except (BrainError, LinkedInError) as e:
                    log.warning("Nudge for lead %s failed: %s", lead.id, e)
                    continue
                self._record(session, lead, "out", "nudge", text)
                lead.warm_nudges += 1
                safe(crm.add_note, lead, f"AI check-in:\n{text}")
                stats["nudges"] += 1
                session.commit()
        log.info("run_followups client=%s %s", client_id, stats)
        return stats

    # ------------------------------------------------------- 6. tracking + sales
    def record_click(self, token: str) -> str | None:
        """Called when someone opens /go/<token>. Returns the client's real checkout URL."""
        with session_scope() as session:
            lead = session.execute(select(Lead).where(Lead.token == token)).scalar_one_or_none()
            if not lead:
                return None
            lead.link_clicks += 1
            session.add(Message(lead_id=lead.id, client_id=lead.client_id, direction="event",
                                kind="click", text="Opened checkout link"))
            crm = self.crm_factory(lead.client)
            if lead.link_clicks == 1:
                safe(crm.add_tags, lead, ["clicked-checkout"])
                safe(crm.add_note, lead, "Opened the checkout link.")
            return lead.client.checkout_url

    def mark_won(self, lead_id: int) -> bool:
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead:
                return False
            self._set_status(session, lead, WON, self.crm_factory(lead.client), force=True)
            return True

    # ---------------------------------------------------------- 7. weekly report
    def client_stats(self, session, client: Client, days: int = 7) -> dict:
        since = utcnow() - timedelta(days=days)

        def count_msgs(direction, kinds):
            return session.execute(select(func.count(Message.id)).where(
                Message.client_id == client.id, Message.direction == direction,
                Message.kind.in_(kinds), Message.created_at >= since)).scalar_one()

        def count_leads(*conds):
            return session.execute(select(func.count(Lead.id)).where(Lead.client_id == client.id, *conds)).scalar_one()

        return {
            "period_days": days,
            "leads_found": count_leads(Lead.created_at >= since, Lead.status != DISQUALIFIED),
            "connection_requests": count_msgs("out", ("invite",)),
            "messages_sent": count_msgs("out", ("opener", "followup", "nudge", "reply")),
            "replies": session.execute(select(func.count(func.distinct(Message.lead_id))).where(
                Message.client_id == client.id, Message.direction == "in", Message.created_at >= since)).scalar_one(),
            "checkout_link_clicks": count_msgs("event", ("click",)),
            "hot_leads_now": count_leads(Lead.status.in_((INTERESTED, LINK_SENT))),
            "waiting_for_you": count_leads(Lead.needs_human.is_(True), Lead.status.notin_(CLOSED)),
            "sales": count_leads(Lead.status == WON, Lead.updated_at >= since),
        }

    def weekly_report(self, client_id: int) -> dict | None:
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client:
                return None
            stats = self.client_stats(session, client, 7)
            try:
                summary = self.brain.weekly_summary(client, stats)
            except BrainError:
                summary = ""
            now = utcnow()
            session.add(Report(client_id=client.id, period_start=now - timedelta(days=7), period_end=now,
                               stats=stats, summary=summary))
            self._email_report(client, stats, summary)
            return stats

    def _email_report(self, client: Client, stats: dict, summary: str):
        s = self.settings
        rows = "".join(f"<tr><td>{k.replace('_', ' ').title()}</td><td><b>{v}</b></td></tr>" for k, v in stats.items())
        html = f"<p>Hi {client.name},</p><p>{summary}</p><table>{rows}</table><p>- DCL AI Closer</p>"
        if not (s.resend_api_key and client.email) or s.dry_run:
            log.info("[REPORT] %s: %s | %s", client.name, stats, summary)
            return
        try:
            r = httpx.post("https://api.resend.com/emails", timeout=30,
                           headers={"Authorization": f"Bearer {s.resend_api_key}"},
                           json={"from": s.report_from_email, "to": [client.email],
                                 "subject": "Your weekly DCL AI Closer report", "html": html})
            r.raise_for_status()
        except httpx.HTTPError as e:
            log.warning("Report email failed for client %s: %s", client.id, e)

    # ------------------------------------------------------------------ jobs
    def active_client_ids(self) -> list[int]:
        with session_scope() as session:
            return list(session.execute(select(Client.id).where(Client.active.is_(True))).scalars())
