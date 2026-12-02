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

import copy
import mimetypes
import logging
import random
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm.attributes import flag_modified

from . import alerts, geo, quality, safety, script
from .brain import BrainError, get_brain
from .config import get_settings
from .crm import CRMError, GHLClient, dcl_note, safe
from .db import session_scope, utcnow
from .linkedin import AccountDisconnected, FilesRefused, LinkedInError, RateLimited, UnipileClient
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

# How strong a lead source is as a buying signal (used to pick who to score/contact first).
SIGNAL_RANK = {"post_comment": 5, "post_author": 4, "post_reaction": 3, "search_url": 2, "keyword_search": 1}


def _split(text: str | None, sep: str = ",") -> list[str]:
    return [x.strip() for x in (text or "").split(sep) if x.strip()]


# Higher number = further down the pipeline. Status never moves backwards automatically.
STAGE_RANK = {NEW: 0, INVITED: 1, CONTACTED: 2, REPLIED: 3, INTERESTED: 4, LINK_SENT: 5, WON: 6}


class QualityFailed(Exception):
    """An AI draft still failed the quality check after one rewrite."""

    def __init__(self, text: str, problems: list[str]):
        super().__init__("; ".join(problems))
        self.text, self.problems = text, problems


class SendFailed(LinkedInError):
    """A reply could not be delivered (LinkedIn or a GHL channel)."""


@dataclass
class InboundMessage:
    account_id: str
    chat_id: str
    sender_provider_id: str
    text: str
    message_id: str = ""
    sender_name: str = ""
    from_self: bool = False


PROJECT_ROOT = Path(__file__).resolve().parent.parent

# A reply only counts as "no" when it really declines (guards against the AI reading "ok thanks" as a polite no,
# which would end a warm conversation with the goodbye line)
_DECLINE_RE = re.compile(r"\b(no|not|nope|nah|don'?t|do not|stop|pass|never|unsubscribe|remove me|no thanks|"
                         r"no need|already have|busy)\b", re.IGNORECASE)


def _last_inbound(lead: "Lead") -> str:
    return next((m.text for m in reversed(lead.messages) if m.direction == "in" and m.text), "")


def _parse_time(value) -> datetime | None:
    """Unipile ISO timestamp -> naive UTC datetime (like utcnow()); None if missing/unreadable."""
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt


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

    # ---------------------------------------------------------- health + alerts
    def _note_li_error(self, client: Client, error: Exception):
        if isinstance(error, AccountDisconnected) and client.linkedin_status != "disconnected":
            self.set_linkedin_status(client, "disconnected", str(error))

    def set_linkedin_status(self, client: Client, status: str, reason: str = ""):
        """ok / disconnected. Going 'disconnected' alerts DCL and emails the client their reconnect link."""
        previous = client.linkedin_status
        client.linkedin_status = status
        client.linkedin_status_at = utcnow()
        if status == "ok" and client.linkedin_connected_at is None:
            client.linkedin_connected_at = utcnow()  # warm-up starts now
        if status == "disconnected" and previous != "disconnected":
            link = f"{self.settings.public_base_url.rstrip('/')}/connect/{client.public_token}"
            client.last_error, client.last_error_at = f"LinkedIn disconnected: {reason[:300]}", utcnow()
            alerts.notify(
                f"linkedin-disconnected:{client.id}",
                "Action needed: reconnect your LinkedIn to keep your AI Closer running",
                f"Hi {client.name},\n\nLinkedIn logged your AI Closer out (this happens after a password change "
                f"or a security check). Your leads are safe, but the AI is paused on LinkedIn until you reconnect "
                f"- it takes 1 minute:\n{link}\n\n- DCL AI Closer",
                client_email=client.email, every_hours=24)
            safe(dcl_note, client.dcl_contact_id, f"⚠️ LinkedIn disconnected for this client. Reconnect link: {link}")
        log.info("LinkedIn status client=%s %s -> %s", client.id, previous, status)

    def refresh_linkedin_status(self, client_id: int) -> str:
        """Ask Unipile whether the client's LinkedIn works. Without the webhook this is how a reconnected
        account is noticed (the AI resumes by itself). Returns Unipile's status ('' if unknown)."""
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client or not client.unipile_account_id:
                return ""
            try:
                status = self.li.account_status(client.unipile_account_id)
            except AccountDisconnected as e:
                self.set_linkedin_status(client, "disconnected", str(e))
                return "disconnected"
            except LinkedInError as e:
                log.warning("Could not check LinkedIn status for client %s: %s", client_id, e)
                return ""
            if status in ("running", "degraded", "partial") and client.linkedin_status != "ok":
                self.set_linkedin_status(client, "ok", f"Unipile status: {status}")
                if (client.last_error or "").startswith("LinkedIn disconnected"):
                    client.last_error = ""
            elif status in ("disconnected", "errored") and client.linkedin_status != "disconnected":
                self.set_linkedin_status(client, "disconnected", f"Unipile status: {status}")
            return status

    def set_linkedin_status_by_account(self, account_id: str, status: str, reason: str = "") -> bool:
        with session_scope() as session:
            client = session.execute(select(Client).where(Client.unipile_account_id == account_id)).scalar_one_or_none()
            if not client:
                return False
            self.set_linkedin_status(client, status, reason)
            return True

    def record_error(self, client_id: int, what: str, error: Exception | str):
        """A job failed for a client: save it (status command) and alert DCL (max every 6 hours)."""
        text = f"{what}: {error}"
        with session_scope() as session:
            client = session.get(Client, client_id)
            if client:
                client.last_error, client.last_error_at = text[:2000], utcnow()
                name = client.name
            else:
                name = f"client {client_id}"
        alerts.notify(f"job-error:{what}:{client_id}", f"DCL AI Closer: {what} failed for {name}", text)

    @staticmethod
    def linkedin_ready(client: Client) -> bool:
        return bool(client.unipile_account_id) and client.linkedin_status != "disconnected"

    def _invite(self, client: Client, lead: Lead, note: str, force: bool = False) -> str:
        """Send a connection request. If LinkedIn refuses the note (too long, or no notes left this month on a
        free account), send the request without a note; the first message then goes out after they accept.
        Returns the note that was actually sent ("" if none)."""
        note = (note or "")[: self.settings.invite_note_max_chars]
        try:
            self.li.send_invite(client.unipile_account_id, lead.provider_id, note, force=force)
            return note
        except (AccountDisconnected, RateLimited):
            raise
        except LinkedInError as e:
            if not note or not any(w in str(e).lower() for w in ("custom message", "character", "note")):
                raise
            log.info("LinkedIn refused the invitation note for lead %s (%s) - sending without a note", lead.id, e)
            if "limit" in str(e).lower():
                self._block_notes_until_next_month(client)
            self.li.send_invite(client.unipile_account_id, lead.provider_id, "", force=force)
            return ""

    @staticmethod
    def _block_notes_until_next_month(client: Client):
        """Free LinkedIn accounts get a few connection notes per month. Once LinkedIn says the limit is reached,
        stop writing notes (no AI cost, no refused requests on the account) until the 1st of next month."""
        now = utcnow()
        first_next = (now.replace(day=1) + timedelta(days=32)).replace(day=1, hour=0, minute=0, second=0,
                                                                         microsecond=0)
        state = dict(client.search_state or {})
        state["notes_blocked_until"] = first_next.isoformat()
        client.search_state = state
        flag_modified(client, "search_state")

    def notes_allowed(self, client: Client) -> bool:
        if not self.settings.invite_with_note:
            return False
        until = _parse_time((client.search_state or {}).get("notes_blocked_until"))
        return until is None or utcnow() >= until

    def _checked(self, lead: Lead, channel: str, kind: str, write, force_link: bool = False) -> str:
        """Write with the AI, then check with quality.py. One rewrite with the problems explained.
        `write(feedback)` returns the raw text. Raises QualityFailed if it still isn't good enough."""
        previous = [m.text for m in lead.messages if m.direction == "out"]
        feedback, text, problems = "", "", []
        for _ in range(2):
            text = self.fill_link(write(feedback).strip(), lead, force=force_link)
            problems = quality.check_message(text, lead_name=lead.name, channel=channel, kind=kind,
                                             allowed_link=self.tracking_link(lead), previous=previous)
            if not problems:
                return text
            feedback = "; ".join(problems)
            log.info("Quality check failed for lead %s (%s): %s", lead.id, kind, feedback)
        raise QualityFailed(text, problems)

    def _hold_for_human(self, lead: Lead, crm, text: str, reason: str, what: str):
        """Don't send; hand the conversation to the client with the draft as a suggestion."""
        lead.needs_human = True
        lead.needs_reply = False
        safe(crm.add_tags, lead, ["needs-human"])
        safe(crm.add_note, lead, f"The AI held back a {what} ({reason}). Please reply personally."
                                 + (f"\n\nSuggested text you can edit:\n{text}" if text else ""))

    def _send_chat(self, client: Client, lead: Lead, text: str, files=None):
        """Send a message on the lead's channel. LinkedIn: existing chat or a new chat with a
        1st-degree connection. Instagram/email: through GHL Conversations."""
        if lead.channel in ("instagram", "facebook", "email"):
            try:
                self.crm_factory(client).send_message(lead, text, lead.channel,
                                                      subject=f"Re: {client.program_name or 'your message'}")
            except CRMError as e:
                raise SendFailed(str(e)) from e
            return
        extra = {"files": files} if files else {}
        if lead.chat_id:
            self.li.send_message(client.unipile_account_id, lead.chat_id, text, force=lead.is_test, **extra)
        else:
            lead.chat_id = self.li.start_chat(client.unipile_account_id, lead.provider_id, text, force=lead.is_test,
                                              **extra)

    # --------------------------------------------------------------- 1. find leads
    def _hard_excluded(self, client: Client, p: dict) -> bool:
        """Cheap filter before any AI call: recruiters, job seekers, competitors (client's exclude list)."""
        words = _split(self.settings.global_exclude_keywords) + _split(client.exclude_keywords)
        text = f"{p.get('headline', '')} {p.get('name', '')}".lower()
        return any(re.search(rf"\b{re.escape(w.lower())}\b", text) for w in words)

    def _collect_candidates(self, client: Client, state: dict) -> dict[str, dict]:
        """Gather people from every lead source. If someone appears twice, keep the strongest signal."""
        s = self.settings
        acc = client.unipile_account_id
        found: dict[str, dict] = {}

        def add(p):
            if not p:
                return
            old = found.get(p["id"])
            if old is None or SIGNAL_RANK.get(p.get("source_type"), 0) > SIGNAL_RANK.get(old.get("source_type"), 0):
                found[p["id"]] = p

        keywords = _split(client.search_keywords)
        used_posts = set(state.get("used_posts", []))

        limited = {"hit": False}

        def stopped() -> bool:
            return client.linkedin_status == "disconnected" or limited["hit"]

        def mine_post(social_id: str, label: str):
            if stopped():
                return
            used_posts.add(social_id)
            try:
                for p in self.li.post_comments(acc, social_id, label):
                    add(p)
                if s.use_reactions:
                    for p in self.li.post_reactions(acc, social_id, label):
                        add(p)
            except LinkedInError as e:
                limited["hit"] = limited["hit"] or isinstance(e, RateLimited)
                self._note_li_error(client, e)
                log.warning("Reading post %s failed: %s", social_id, e)

        sellers = (client.lead_mode or "") == "sellers"

        def from_posts():
            # A) Recent posts about the topic: authors + commenters + likers (people interested RIGHT NOW)
            if s.use_post_search:
                for kw in keywords:
                    if stopped():
                        break
                    try:
                        posts = self.li.search_posts(acc, kw, limit=s.posts_per_keyword)
                    except LinkedInError as e:
                        limited["hit"] = limited["hit"] or isinstance(e, RateLimited)
                        self._note_li_error(client, e)
                        log.warning("Post search '%s' failed: %s", kw, e)
                        continue
                    for post in posts:
                        if post["social_id"] in used_posts:
                            continue
                        add(post.get("author"))
                        if sellers:
                            used_posts.add(post["social_id"])  # sellers: the author is the lead, not the likers
                        else:
                            mine_post(post["social_id"], f"engaged with a post about '{kw}'")

            if sellers:
                state["used_posts"] = sorted(used_posts)[-2000:]
                return
            # B) Specific posts the client gave us (e.g. a competitor's or influencer's popular post)
            for url in _split(client.topic_post_urls):
                try:
                    sid = self.li.resolve_post_id(acc, url)
                except LinkedInError as e:
                    self._note_li_error(client, e)
                    log.warning("Post %s could not be read: %s", url, e)
                    sid = None
                if sid and sid not in used_posts:
                    mine_post(sid, "engaged with a post the client picked")
            # C) Posts of creators the client's buyers follow (setup form: "creators your buyers follow")
            for creator in _split(client.creators.replace("\n", ",")):
                try:
                    posts = self.li.creator_posts(acc, creator, limit=s.creator_posts_per_day)
                except LinkedInError as e:
                    self._note_li_error(client, e)
                    log.warning("Creator %s failed: %s", creator, e)
                    continue
                for post in posts:
                    if post["social_id"] not in used_posts:
                        mine_post(post["social_id"], f"engaged with a post by {post.get('creator') or creator}")
            state["used_posts"] = sorted(used_posts)[-2000:]

        def from_searches():
            # D) Saved LinkedIn / Sales Navigator searches (precise filters), next page each day
            cursors = state.setdefault("cursors", {})
            searches = [("url:" + u[:300], dict(search_url=u)) for u in _split(client.search_urls, sep="\n")]
            # E) Keyword people searches, next page each day
            api = client.linkedin_search_api or "classic"
            loc_ids = self._location_ids(client, state) if api == "classic" else []
            searches += [("kw:" + kw, dict(keywords=kw, api=api, **({"location_ids": loc_ids} if loc_ids else {})))
                         for kw in keywords]
            for key, kwargs in searches:
                if stopped():
                    break
                try:
                    people, next_cursor = self.li.search_people(acc, limit=s.search_page_size, cursor=cursors.get(key), **kwargs)
                except LinkedInError as e:
                    limited["hit"] = limited["hit"] or isinstance(e, RateLimited)
                    self._note_li_error(client, e)
                    log.warning("Search %s failed: %s", key, e)
                    continue
                cursors[key] = next_cursor  # None = reached the end -> starts again from page 1 next time
                for p in people:
                    add(p)

        # Engaged buyers: post engagement first (strongest signal). Sellers: their own profiles first.
        for source in ((from_searches, from_posts) if sellers else (from_posts, from_searches)):
            if not stopped():
                source()
        self._collect_rate_limited = limited["hit"]
        return found

    @staticmethod
    def outside_targets(client: Client, location: str) -> bool:
        """True only when the location is clearly outside client.target_locations (unknown = not outside)."""
        return geo.location_matches(location, _split(client.target_locations)) is False

    def _location_ids(self, client: Client, state: dict) -> list[str]:
        """LinkedIn location ids for client.target_locations, looked up once and remembered in search_state."""
        names = [n for n in _split(client.target_locations) if n]
        if not names:
            return []
        cache = state.setdefault("location_ids", {})
        for name in names:
            if name not in cache:
                try:
                    cache[name] = self.li.location_id(client.unipile_account_id, name)
                except LinkedInError as e:
                    log.warning("Location '%s' could not be looked up: %s", name, e)
                    continue
        return [cache[n] for n in names if cache.get(n)]

    def find_leads(self, client_id: int, ignore_backlog: bool = False, score_cap: int | None = None,
                   buyer_list: bool = False) -> dict:
        s = self.settings
        stats = {"found": 0, "new": 0, "excluded": 0, "enriched": 0, "scored": 0, "qualified": 0}
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client or not client.active:
                return stats
            crm = self.crm_factory(client)

            if not self.linkedin_ready(client):
                stats["skipped"] = "LinkedIn not connected"
                return stats

            # Don't over-collect: if enough good leads are already waiting, save searches and AI cost.
            waiting = session.execute(select(func.count(Lead.id)).where(
                Lead.client_id == client.id, Lead.status == NEW, Lead.paused.is_(False))).scalar_one()
            capacity = safety.invite_cap(client) + safety.message_cap(client)
            if not ignore_backlog and waiting >= capacity * s.backlog_days:
                stats["skipped"] = f"{waiting} leads already waiting"
                return stats

            state = copy.deepcopy(client.search_state or {})
            self._collect_rate_limited = False
            candidates = self._collect_candidates(client, state)
            if self._collect_rate_limited:
                stats["rate_limited"] = True  # LinkedIn said "slow down": score what we have, search no more today
            client.search_state = state
            flag_modified(client, "search_state")
            stats["found"] = len(candidates)

            known = set(session.execute(select(Lead.provider_id).where(Lead.client_id == client.id)).scalars())
            fresh = []
            for pid, p in candidates.items():
                if pid in known or pid == client.linkedin_provider_id:
                    continue
                if self._hard_excluded(client, p):
                    stats["excluded"] += 1
                    continue
                fresh.append(p)
            # Strongest signals first (commenters, post authors), then the rest
            fresh.sort(key=lambda p: SIGNAL_RANK.get(p.get("source_type"), 0), reverse=True)
            fresh = fresh[: score_cap or s.leads_to_score_per_day]
            stats["new"] = len(fresh)

            # Read full profiles of the top candidates so Claude scores from real detail, not just a headline.
            # Slowly (a few seconds apart, like a person) and stop at the first "too many requests".
            for n, p in enumerate(fresh[: s.enrich_profiles_per_day]):
                if n:
                    self.sleep(random.uniform(2, 5))
                try:
                    full = self.li.get_profile(client.unipile_account_id, p.get("public_identifier") or p["id"])
                except RateLimited as e:
                    log.info("Profile reads paused for client %s: %s", client.id, e)
                    stats["rate_limited"] = True
                    break
                except LinkedInError as e:
                    self._note_li_error(client, e)
                    log.debug("Profile read failed for %s: %s", p["id"], e)
                    continue
                if full:
                    p["about"] = full.get("about", "")
                    p["headline"] = full.get("headline") or p.get("headline", "")
                    p["location"] = full.get("location") or p.get("location", "")
                    p["is_connected"] = p.get("is_connected") or full.get("is_connected")
                    stats["enriched"] += 1

            # Clearly outside the target countries: don't score or contact; remember so they aren't re-checked
            if client.target_locations:
                keep = []
                for p in fresh:
                    if self.outside_targets(client, p.get("location", "")):
                        stats["excluded"] += 1
                        session.add(Lead(client_id=client.id, provider_id=p["id"],
                                         public_identifier=p.get("public_identifier", ""), name=p.get("name", ""),
                                         headline=p.get("headline", ""), location=p.get("location", ""),
                                         profile_url=p.get("profile_url", ""), source=p.get("source", ""),
                                         source_type=p.get("source_type", ""), score=0, status=DISQUALIFIED,
                                         score_reason=f"outside target locations ({p.get('location', '')})"))
                    else:
                        keep.append(p)
                fresh = keep
                session.flush()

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
                    if sc is None:
                        continue  # not scored -> may be found again another day
                    stats["scored"] += 1
                    lead = Lead(
                        client_id=client.id, provider_id=p["id"], public_identifier=p.get("public_identifier", ""),
                        name=p.get("name", ""), headline=p.get("headline", ""), location=p.get("location", ""),
                        profile_url=p.get("profile_url", ""), source=p.get("source", ""),
                        source_type=p.get("source_type", ""), intent_signal=p.get("signal", ""),
                        about=p.get("about", ""), is_connected=bool(p.get("is_connected")),
                        score=sc.score, score_reason=f"{sc.reason} (fit {sc.fit}/10, interest {sc.intent}/10)",
                        angle=sc.angle if sc.score >= s.min_lead_score else "",
                        status=NEW if sc.score >= s.min_lead_score else DISQUALIFIED,
                        on_buyer_list=buyer_list,
                    )
                    session.add(lead)
                    session.flush()
                    if lead.status == NEW:
                        stats["qualified"] += 1
                        safe(crm.ensure_contact, lead)
                        if buyer_list:
                            safe(crm.add_tags, lead, ["day1-buyer-list"])
            last = dict(client.search_state or {})
            last["last_search"] = {"at": utcnow().isoformat(timespec="minutes"), **stats}
            client.search_state = last
            flag_modified(client, "search_state")
        log.info("find_leads client=%s %s", client_id, stats)
        return stats

    def fill_leads(self, client_id: int, target: int | None = None, max_rounds: int = 6) -> dict:
        """Search in rounds (next page of every search each round) until `target` good leads are waiting
        (default: today's invitation limit), or the sources run dry."""
        total = {"rounds": 0, "found": 0, "scored": 0, "qualified": 0}
        for _ in range(max_rounds):
            with session_scope() as session:
                client = session.get(Client, client_id)
                if not client or not client.active:
                    break
                goal = target or safety.invite_cap(client)
                waiting = session.execute(select(func.count(Lead.id)).where(
                    Lead.client_id == client_id, Lead.status == NEW, Lead.paused.is_(False))).scalar_one()
            total["waiting"] = waiting
            if waiting >= goal:
                break
            r = self.find_leads(client_id, ignore_backlog=True, score_cap=150)
            total["rounds"] += 1
            for k in ("found", "scored", "qualified"):
                total[k] += r.get(k, 0)
            if r.get("rate_limited") or r.get("skipped") or r.get("new", 0) == 0:
                total["stopped"] = r.get("skipped") or ("LinkedIn rate limit - try again later" if r.get("rate_limited")
                                                        else "no new people in the searches right now")
                break
        with session_scope() as session:
            total["waiting"] = session.execute(select(func.count(Lead.id)).where(
                Lead.client_id == client_id, Lead.status == NEW, Lead.paused.is_(False))).scalar_one()
        if total["rounds"] == max_rounds and "stopped" not in total:
            total["stopped"] = f"searched {max_rounds} rounds (run again, or the daily search adds more)"
        log.info("fill_leads client=%s %s", client_id, total)
        return total

    def build_buyer_list(self, client_id: int, size: int | None = None) -> dict:
        """The $47 Day-1 Buyer List: collect ~300 qualified leads (mostly people who just commented on
        posts about the topic or by the creators the client named) before the Closer goes live."""
        s = self.settings
        size = size or s.buyer_list_size
        total = {"rounds": 0, "qualified": 0, "scored": 0}
        with session_scope() as session:
            already = session.execute(select(func.count(Lead.id)).where(
                Lead.client_id == client_id, Lead.on_buyer_list.is_(True), Lead.status != DISQUALIFIED)).scalar_one()
        total["qualified"] = already
        for _ in range(s.buyer_list_max_rounds):
            if total["qualified"] >= size:
                break
            r = self.find_leads(client_id, ignore_backlog=True, score_cap=150, buyer_list=True)
            total["rounds"] += 1
            total["qualified"] += r.get("qualified", 0)
            total["scored"] += r.get("scored", 0)
            if r.get("new", 0) == 0:
                break  # every source is used up for now; the daily job keeps adding more
        with session_scope() as session:
            client = session.get(Client, client_id)
            if client:
                client.buyer_list_done_at = utcnow()
        total["target"] = size
        total["complete"] = total["qualified"] >= size
        log.info("build_buyer_list client=%s %s", client_id, total)
        return total

    def handle_ghl_inbound(self, location_id: str, contact_id: str, text: str, channel: str,
                           name: str = "", message_id: str = "") -> tuple[int | None, int | None]:
        """Someone wrote to the client on Instagram, Facebook Messenger or email (GHL workflow webhook).
        The same AI answers through GHL. Returns (lead_id, message_id) if the AI should answer."""
        channel = channel if channel in ("instagram", "facebook", "email") else "instagram"
        with session_scope() as session:
            client = session.execute(select(Client).where(Client.ghl_location_id == location_id)).scalar_one_or_none()
            if not client or not client.active or not text.strip() or not contact_id:
                return None, None
            if message_id and session.execute(select(Message.id).where(Message.external_id == message_id)).first():
                return None, None
            crm = self.crm_factory(client)
            lead = session.execute(select(Lead).where(
                Lead.client_id == client.id, Lead.ghl_contact_id == contact_id)).scalar_one_or_none()
            if lead is None:
                lead = Lead(client_id=client.id, provider_id=f"ghl:{contact_id}", ghl_contact_id=contact_id,
                            name=name or "", channel=channel, source=f"wrote on {channel}", source_type="inbound",
                            status=REPLIED, score=0, score_reason="inbound message", is_connected=True)
                session.add(lead)
                session.flush()
                safe(crm.ensure_opportunity, lead)
                safe(crm.move_stage, lead)
            else:
                lead.channel = channel  # answer on the channel they just used
            saved = self._record(session, lead, "in", "inbound", text, message_id or None)
            lead.warm_nudges = 0
            self._set_status(session, lead, REPLIED, crm)
            if safety.looks_like_opt_out(text):
                self._set_status(session, lead, OPTED_OUT, crm, force=True)
                safe(crm.add_tags, lead, ["opted-out"])
                return None, None
            if lead.paused or lead.needs_human or lead.status in CLOSED:
                return None, None
            lead.needs_reply = True
            return lead.id, saved.id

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
                if (lead.status == NEW and not lead.is_test and client.target_locations
                        and self.outside_targets(client, lead.location)):
                    lead.status = DISQUALIFIED
                    lead.score_reason = f"outside target locations ({lead.location}); {lead.score_reason or ''}"
                    continue
                if not self.linkedin_ready(client):
                    break
                needs_invite = not lead.is_connected
                if needs_invite and safety.remaining_invites(session, client) <= 0:
                    continue
                if not needs_invite and safety.remaining_cold_messages(session, client) <= 0:
                    continue
                with_note = needs_invite and self.notes_allowed(client)
                try:
                    text, sent_note = "", ""
                    if script.is_script(client):
                        if with_note:
                            text = self._script_note(client, lead)
                        elif not needs_invite:  # accepted a request that had no note -> step A right away
                            text = script.fill_name(script.templates(client)["A"], lead)
                    elif with_note or not needs_invite:
                        text = self._checked(lead, "linkedin", "invite" if needs_invite else "message",
                                             lambda fb: self.brain.write_opener(client, lead, as_invite_note=with_note,
                                                                                feedback=fb))
                    if needs_invite:
                        sent_note = self._invite(client, lead, text, force=lead.is_test)
                        self._record(session, lead, "out", "invite", sent_note)
                        lead.status = INVITED
                        if sent_note:
                            lead.first_contact_at = utcnow()
                        self._script_mark(client, lead, "note" if sent_note else "")
                    else:
                        text, with_video = self._send_step_a(client, lead, text)
                        self._record(session, lead, "out", "opener", text)
                        lead.first_contact_at = utcnow()
                        self._set_status(session, lead, CONTACTED, crm)
                        self._script_mark(client, lead, "C" if with_video else "A")
                        if with_video:
                            safe(crm.ensure_contact, lead)
                            safe(crm.add_tags, lead, [script.TAGS["video"]])
                except QualityFailed as q:
                    safe(crm.ensure_contact, lead)
                    self._hold_for_human(lead, crm, q.text, f"quality check: {q}", "first message")
                    continue
                except (BrainError, LinkedInError) as e:
                    self._note_li_error(client, e)
                    log.warning("Outreach to lead %s failed: %s", lead.id, e)
                    continue
                safe(crm.ensure_contact, lead)
                safe(crm.move_stage, lead)
                if needs_invite and script.is_script(client):
                    safe(crm.add_tags, lead, [script.TAGS["invited"]])
                if needs_invite:
                    note = (f"Connection request sent from LinkedIn with this note:\n{sent_note}" if sent_note else
                            "Connection request sent from LinkedIn without a note (LinkedIn allows only a few "
                            "notes a month on a free account).")
                    if script.is_script(client) and not sent_note:
                        note += ("\nWhen they accept, the AI sends this first message:\n"
                                 + script.fill_name(script.templates(client)["A"], lead))
                    safe(crm.add_note, lead, note)
                elif text:
                    safe(crm.add_note, lead, f"AI sent first message:\n{text}")
                sent += 1
                session.commit()
                if pace and not self.settings.dry_run:
                    self.sleep(safety.pause_between_sends())
        log.info("send_outreach client=%s sent=%s", client_id, sent)
        return sent

    def contact_test_lead(self, lead_id: int) -> str:
        """Live test: send the first message to the owner's test lead right now (any day/hour, real send
        even while DRY_RUN=true). Their reply is then answered like any lead's."""
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead or not lead.is_test:
                return "not a test lead"
            # Invited without a note and not messaged yet: if they accepted, send the opener as a message now
            # (works even before the Unipile webhook has told us about the acceptance).
            accepted_check = lead.status == INVITED and lead.first_contact_at is None and lead.channel == "linkedin"
            if lead.status != NEW and not accepted_check:
                return f"already {lead.status}"
            client = lead.client
            crm = self.crm_factory(client)
            as_message = lead.is_connected or accepted_check
            with_note = not as_message and self.notes_allowed(client)
            scripted = script.is_script(client)
            try:
                if scripted and accepted_check:
                    text, step = script.fill_name(script.templates(client)["A"], lead), "A"
                elif scripted:
                    # Already connected (e.g. your own test profile): the note is sent as a chat message, so the
                    # whole script can be tested; test-next then plays step A.
                    text, step = self._script_note(client, lead), "note"
                else:
                    text, step = self._checked(lead, "linkedin", "message" if as_message else "invite",
                                               lambda fb: self.brain.write_opener(client, lead, as_invite_note=with_note,
                                                                                  feedback=fb)), ""
                if as_message:
                    try:
                        self._send_chat(client, lead, text)
                    except (AccountDisconnected, RateLimited):
                        raise
                    except LinkedInError as e:
                        if accepted_check:
                            return ("not sent - if the connection request isn't accepted yet, accept it on "
                                    f"LinkedIn and run test-send again. LinkedIn/Unipile said: {e}")
                        raise
                    if not lead.is_connected or scripted:
                        lead.is_connected, lead.connected_at = True, utcnow()
                    self._record(session, lead, "out", "opener", text)
                    lead.first_contact_at = utcnow()
                    self._set_status(session, lead, CONTACTED, crm)
                    self._script_mark(client, lead, step)
                else:
                    sent_note = self._invite(client, lead, text, force=True)
                    self._record(session, lead, "out", "invite", sent_note)
                    lead.status = INVITED
                    self._script_mark(client, lead, "note" if sent_note else "")
                    if scripted:
                        safe(crm.ensure_contact, lead)
                        safe(crm.add_tags, lead, [script.TAGS["invited"]])
                    if sent_note:
                        lead.first_contact_at = utcnow()
                    else:
                        text = "(connection request without a note - LinkedIn refused the note; the AI's first " \
                               "message will be sent after you accept)"
                    safe(crm.move_stage, lead)
            except QualityFailed as q:
                return f"held by the quality check: {q}"
            except (BrainError, LinkedInError) as e:
                self._note_li_error(client, e)
                return f"failed: {e}"
            safe(crm.add_note, lead, f"TEST - AI sent first message:\n{text}")
            kind = "message" if as_message else "connection request"
            return f"sent ({kind}): {text}"

    def check_test_replies(self, lead_id: int, delay: bool = False) -> list[str]:
        """Live test without the Unipile webhook: read the test lead's LinkedIn chat, save new replies and let
        the AI answer the latest one now. Returns lines describing what happened (empty = nothing new)."""
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead or not lead.is_test:
                return ["not a test lead"]
            if not lead.chat_id:
                return ["no LinkedIn chat yet - run test-send first"]
            account_id, chat_id = lead.client.unipile_account_id, lead.chat_id
        return self._read_chat(lead_id, account_id, chat_id, delay=delay)

    def _read_chat(self, lead_id: int, account_id: str, chat_id: str, delay: bool = True) -> list[str]:
        """Save the lead's new messages from a LinkedIn chat and let the AI answer the latest one."""
        try:
            messages = self.li.chat_messages(account_id, chat_id)
        except LinkedInError as e:
            return [f"could not read the chat: {e}"]
        with session_scope() as session:
            since = session.get(Lead, lead_id).first_contact_at  # ignore replies from before a test-reset
        out, last = [], None
        for m in reversed(messages):  # oldest first
            if m["is_sender"] or m["is_event"] or not m["text"].strip():
                continue
            sent_at = _parse_time(m.get("timestamp"))
            if since and sent_at and sent_at < since:
                continue
            got_id, saved_id = self.handle_inbound(InboundMessage(
                account_id=account_id, chat_id=chat_id, sender_provider_id=m["sender_id"], text=m["text"],
                message_id=m["id"]))
            if saved_id:
                out.append(f"They wrote: {m['text']}")
                last = (got_id, saved_id)
        if last:
            result = self.respond_to_lead(last[0], last[1], delay=delay)
            with session_scope() as session:
                reply = session.execute(select(Message.text).where(
                    Message.lead_id == lead_id, Message.direction == "out", Message.kind.in_(("reply", "video")))
                    .order_by(Message.id.desc())).scalars().first()
            if result.startswith("replied") and reply:
                out.append(f"AI answered ({result.split(':', 1)[-1]}): {reply}")
            else:
                out.append(f"AI did not send an answer: {result} (see the notes on the contact in GHL)")
        return out

    def check_replies(self, client_id: int) -> int:
        """Every 5 min: read the newest LinkedIn chats and answer leads who wrote, so replies are handled (and the
        owner is emailed) even without the Unipile webhook. One API call, plus one per chat with a new message."""
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client or not client.active or not self.linkedin_ready(client):
                return 0
            account_id = client.unipile_account_id
        try:
            chats = self.li.recent_chats(account_id)
        except LinkedInError as e:
            with session_scope() as session:
                self._note_li_error(session.get(Client, client_id), e)
            log.warning("Could not read LinkedIn chats for client %s: %s", client_id, e)
            return 0
        handled = 0
        for chat in chats:
            if chat["last_from_me"] or not chat["id"]:
                continue
            with session_scope() as session:
                lead = session.execute(select(Lead).where(Lead.client_id == client_id, Lead.chat_id == chat["id"])
                                       ).scalars().first()
                if lead is None and chat["user_id"]:
                    lead = session.execute(select(Lead).where(Lead.client_id == client_id,
                                                              Lead.provider_id == chat["user_id"])).scalars().first()
                if lead is None:
                    continue  # the owner's normal LinkedIn conversations - not ours
                newest = _parse_time(chat["last_message_at"])
                known = max([t for t in (lead.last_inbound_at, lead.last_outbound_at) if t] or [None]) \
                    if (lead.last_inbound_at or lead.last_outbound_at) else None
                if newest and known and newest <= known:
                    continue  # nothing new since we last looked
                lead_id = lead.id
            lines = self._read_chat(lead_id, account_id, chat["id"])
            handled += sum(1 for x in lines if x.startswith("They wrote"))
        if handled:
            log.info("check_replies client=%s: %s new message(s)", client_id, handled)
        return handled

    def reset_test_lead(self, lead_id: int) -> list[str]:
        """Start a live test again: delete the AI's messages from the LinkedIn chat (where LinkedIn still allows
        it), forget the conversation and put the test lead back to 'new'. The next test-send writes a fresh opener."""
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead or not lead.is_test:
                return ["not a test lead"]
            client = lead.client
            ours = {(m.text or "").strip() for m in lead.messages if m.direction == "out" and m.text}
            out = []
            if lead.chat_id and ours:
                try:
                    chat = self.li.chat_messages(client.unipile_account_id, lead.chat_id, limit=50)
                except LinkedInError as e:
                    chat = []
                    out.append(f"could not read the chat: {e}")
                deleted = failed = 0
                for m in chat:
                    if m["is_sender"] and m["text"].strip() in ours:
                        try:
                            self.li.delete_message(client.unipile_account_id, lead.chat_id, m["id"], force=True)
                            deleted += 1
                        except LinkedInError as e:
                            failed += 1
                            log.info("Could not delete message %s: %s", m["id"], e)
                out.append(f"deleted {deleted} AI message(s) on LinkedIn"
                           + (f"; {failed} could not be deleted (LinkedIn only allows it for recent messages)"
                              if failed else ""))
            for m in list(lead.messages):
                session.delete(m)
            lead.status = NEW
            lead.first_contact_at = lead.last_outbound_at = lead.last_inbound_at = None
            lead.needs_reply = lead.needs_human = lead.paused = False
            lead.followup_step = lead.warm_nudges = 0
            crm = self.crm_factory(client)
            safe(crm.move_stage, lead)
            safe(crm.add_note, lead, "TEST reset - the conversation starts again.")
            out.append(f"test lead {lead.id} is back to 'new' (your own replies stay in the chat but are ignored)")
            return out

    # ------------------------------------------------- script flow (closer/script.py)
    def _script_mark(self, client: Client, lead: Lead, step: str):
        if script.is_script(client):
            lead.script_step, lead.script_step_at = step, utcnow()

    def _script_checked(self, lead: Lead, kind: str, write) -> str:
        """Like _checked, without the 'repeats an earlier message' rule (the script repeats its question on
        purpose) and with no links at all."""
        feedback, text, problems = "", "", []
        for _ in range(2):
            text = (write(feedback) or "").strip()
            problems = quality.check_message(text, lead_name=lead.name, channel=lead.channel or "linkedin", kind=kind)
            if quality.URL_RE.search(text):
                problems.append("it contains a link - the script never sends links")
            if not problems:
                return text
            feedback = "; ".join(problems)
            log.info("Quality check failed for lead %s (%s): %s", lead.id, kind, feedback)
        raise QualityFailed(text, problems)

    def _script_note(self, client: Client, lead: Lead) -> str:
        template = script.prefill(script.templates(client)["note"], lead)
        return self._script_checked(lead, "invite",
                                    lambda fb: self.brain.write_script_note(client, lead, template, feedback=fb))

    def _script_accepted(self, session, client: Client, lead: Lead, crm):
        if script.is_script(client):
            safe(crm.add_tags, lead, [script.TAGS["accepted"]])
            self._record(session, lead, "event", "accepted", "")

    def _demo_video(self, client: Client) -> list:
        """The client's demo video as [(filename, bytes, mimetype)] (a URL or a file path; LinkedIn max 20 MB)."""
        src = (client.demo_video_url or "").strip()
        if not src:
            raise SendFailed("no demo video set (python -m closer.cli set <id> demo_video_url=...)")
        cache = self.__dict__.setdefault("_video_cache", {})
        if src not in cache:
            name = src.split("?")[0].rstrip("/").rsplit("/", 1)[-1] or "demo.mp4"
            mime = mimetypes.guess_type(name)[0] or ""
            if src.startswith(("http://", "https://")):
                try:
                    r = httpx.get(src, timeout=120, follow_redirects=True)
                    r.raise_for_status()
                except httpx.HTTPError as e:
                    raise SendFailed(f"could not download the demo video: {e}") from e
                data, mime = r.content, mime or r.headers.get("content-type", "").split(";")[0]
            else:
                path = Path(src).expanduser()
                if not path.is_absolute():  # e.g. media/AI_Closer_Demo_v2.mp4, shipped with the code
                    path = PROJECT_ROOT / path
                try:
                    with open(path, "rb") as f:
                        data = f.read()
                except OSError as e:
                    raise SendFailed(f"could not read the demo video: {e}") from e
            if not mime.startswith("video/"):
                raise SendFailed(f"the demo video link does not give a video file ({mime or 'unknown type'}) - "
                                 "use a direct download link to the .mp4")
            if len(data) > 20 * 1024 * 1024:
                raise SendFailed("the demo video is larger than 20 MB (LinkedIn's limit)")
            if "." not in name:
                name += mimetypes.guess_extension(mime) or ".mp4"
            cache[src] = [(name, data, mime)]
        return cache[src]

    def _video_link(self, client: Client) -> str:
        """Public link to the demo video: the URL itself, or our server's /media/... for a file in media/."""
        src = (client.demo_video_url or "").strip()
        if src.startswith(("http://", "https://")):
            return src
        base = self.settings.public_base_url.rstrip("/")
        path = Path(src)
        if base.startswith("https://") and not path.is_absolute() and path.parts[:1] == ("media",):
            return f"{base}/{path.as_posix()}"
        return ""

    def _send_video(self, client: Client, lead: Lead, text: str, files) -> str:
        """Send the text with the video attached. If Unipile refuses every attachment format, send the text
        with a link that plays the video instead. Returns the text that was sent."""
        try:
            self._send_chat(client, lead, text, files=files)
            return text
        except FilesRefused as e:
            link = self._video_link(client)
            if not link:
                raise
            log.warning("Video attachment refused for lead %s (%s) - sending a link instead", lead.id, e)
            text = f"{text}\n{link}".strip()
            self._send_chat(client, lead, text)
            return text

    def _send_step_a(self, client: Client, lead: Lead, text: str) -> tuple[str, bool]:
        """Send step A; with the video_with_first_dm option the demo video goes with it. If the video can't be
        loaded the plain message is sent. Returns (text sent, video attached?)."""
        if script.is_script(client) and script.video_with_first_dm(client):
            try:
                files = self._demo_video(client)
            except SendFailed as e:
                log.warning("Video not attached to the first message for lead %s: %s", lead.id, e)
            else:
                return self._send_video(client, lead, text, files), True
        self._send_chat(client, lead, text)
        return text, False

    def _script_respond(self, session, client: Client, lead: Lead, crm) -> str:
        tpl = {k: script.prefill(v, lead) for k, v in script.templates(client).items()}
        step = lead.script_step or ""
        people = script.audience(lead)[0]
        context, question = (x.format(people=people) for x in script.STEP_CONTEXT.get(step, script.STEP_CONTEXT[""]))
        not_now = {"B": {"answered"}, "C": {"answered", "wants_video"}, "D": {"answered", "wants_video"}}.get(step, set())
        feedback, decision, text, problems = "", None, "", []
        try:
            for _ in range(2):
                decision = self.brain.decide_script(client, lead, context, question, tpl, feedback=feedback)
                if decision.intent == "no" and not _DECLINE_RE.search(_last_inbound(lead)):
                    feedback = ("They did not decline - there is no 'no', 'not', 'don't', 'stop' or 'pass' in their "
                                "message. Friendly replies like 'thanks', 'interesting', 'I'll check it' are 'other': "
                                f"answer briefly and ask: {question}")
                    problems = [feedback]
                    continue
                if decision.intent in not_now:
                    feedback = (f"'{decision.intent}' is not possible at this point ({context}) - classify the "
                                f"message again; if it is not yes/no, answer briefly and ask: {question}")
                    problems = [feedback]
                    continue
                if decision.needs_human or decision.intent in ("yes", "no", "asked_if_ai"):
                    problems = []
                    break
                text = decision.reply.strip()
                problems = quality.check_message(text, lead_name=lead.name, channel="linkedin")
                if quality.URL_RE.search(text):
                    problems.append("it contains a link - the script never sends links")
                if not problems:
                    break
                feedback = "; ".join(problems)
                log.info("Quality check failed for script reply to lead %s: %s", lead.id, feedback)
        except BrainError as e:
            lead.needs_human, lead.needs_reply = True, False
            safe(crm.add_tags, lead, ["needs-human"])
            safe(crm.add_note, lead, f"AI could not answer ({e}). Please reply personally.")
            return "escalated_error"

        intent = decision.intent
        if intent == "no" and not _DECLINE_RE.search(_last_inbound(lead)):
            # The AI insisted on "no" for a message without any declining word: let the owner decide.
            self._hold_for_human(lead, crm, "", "the AI read this as a 'no', but they did not decline", "reply")
            return "held_unclear_no"
        if intent == "yes":
            return self._script_yes(session, client, lead, crm)
        if intent == "no":
            lead.needs_reply = False
            goodbye = self._script_goodbye(session, client, lead)
            self._set_status(session, lead, LOST, crm, force=True)
            safe(crm.add_tags, lead, [script.TAGS["no"]])
            self._record(session, lead, "event", "no", "")
            safe(crm.add_note, lead, "Said no - the AI " + (f"answered \"{goodbye}\" and " if goodbye else "")
                 + "stopped; it will never message them again.")
            return "no"
        if decision.needs_human or intent == "asked_if_ai":
            lead.needs_human, lead.needs_reply = True, False
            safe(crm.add_tags, lead, ["needs-human"])
            safe(crm.add_note, lead, f"AI handed this conversation to you: {decision.human_reason or intent}")
            return "escalated"
        if problems:
            self._hold_for_human(lead, crm, text, f"quality check: {'; '.join(problems)}", "reply")
            return "held_quality"

        files, kind, new_step = None, "reply", None
        if intent == "answered":
            new_step = "B"
        elif intent == "wants_video":
            try:
                files = self._demo_video(client)
            except SendFailed as e:
                self._hold_for_human(lead, crm, text, f"video not sent: {e}", "video")
                return "held_video"
            kind, new_step = "video", "C"
        try:
            if files:
                text = self._send_video(client, lead, text, files)
            else:
                self._send_chat(client, lead, text)
        except LinkedInError as e:
            self._note_li_error(client, e)
            log.warning("Script reply to lead %s failed: %s", lead.id, e)
            return "send_failed"
        self._record(session, lead, "out", kind, text)
        lead.needs_reply = False
        if new_step:
            self._script_mark(client, lead, new_step)
        if kind == "video":
            safe(crm.add_tags, lead, [script.TAGS["video"]])
        safe(crm.add_note, lead, f"AI replied ({intent}{', video attached' if files else ''}):\n{text}")
        return f"replied:{intent}"

    def _script_goodbye(self, session, client: Client, lead: Lead) -> str:
        """NO / STOP: one polite closing line ("Thank you, {Name}. All the best!"), then nothing ever again."""
        text = script.fill_name(script.templates(client).get("no", ""), lead).strip()
        if not text or lead.channel != "linkedin":
            return ""
        try:
            self._send_chat(client, lead, text)
        except LinkedInError as e:
            self._note_li_error(client, e)
            log.warning("Goodbye message to lead %s failed: %s", lead.id, e)
            return ""
        self._record(session, lead, "out", "reply", text)
        return text

    def _script_yes(self, session, client: Client, lead: Lead, crm) -> str:
        """YES: the bot stops for this person and the client is told right away - they close it themselves."""
        lead.needs_human, lead.needs_reply = True, False
        self._set_status(session, lead, INTERESTED, crm)
        safe(crm.add_tags, lead, [script.TAGS["yes"], "hot-lead"])
        last = next((m.text for m in reversed(lead.messages) if m.direction == "in"), "")
        self._record(session, lead, "event", "yes", last)
        safe(crm.add_note, lead, f"YES - {lead.name} wants it. The AI stopped; close them personally.\n"
                                 f"Their message: {last}")
        self._yes_alert(client, lead, last, key=f"yes-{lead.id}-{lead.last_inbound_at}")
        return "yes"

    def _yes_alert(self, client: Client, lead: Lead, last: str, key: str, test: bool = False) -> bool:
        body = ((("TEST ALERT - this is how a YES alert looks.\n\n") if test else "")
                + f"{lead.name} said YES on LinkedIn - the AI stopped, please close them yourself now.\n\n"
                f"Their message: {last}\nProfile: {lead.profile_url}\nHeadline: {lead.headline}\n\n"
                f"Conversation:\n" + "\n".join(f"{'Them' if m.direction == 'in' else 'You'}: {m.text}"
                                               for m in lead.messages if m.direction in ("in", "out") and m.text))
        subject = f"{'TEST - ' if test else ''}YES from {lead.name} - close now"
        return alerts.notify(key, subject, body, client_email=client.email, every_hours=0)

    def send_test_alert(self, lead_id: int) -> str:
        """Send the YES alert (email + WhatsApp) for a test lead now, without changing the conversation."""
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead or not lead.is_test:
                return "not a test lead"
            client = lead.client
            s = self.settings
            self._yes_alert(client, lead, "Yes, I'm interested - can you hold a spot for me?",
                            key=f"test-yes-{lead.id}-{utcnow().isoformat()}", test=True)
            to = [e for e in {s.alert_email, client.email} if e]
            channels = []
            if s.resend_api_key and to:
                channels.append(f"email to {', '.join(to)}")
            if s.whatsapp_alert_phone and s.callmebot_api_key:
                channels.append(f"WhatsApp to {s.whatsapp_alert_phone}")
            if not channels:
                return ("not sent: no alert channel set up. Add RESEND_API_KEY + ALERT_EMAIL (and set <id> email=...) "
                        "or WHATSAPP_ALERT_PHONE + CALLMEBOT_API_KEY to .env")
            return f"sent test YES alert for {lead.name}: {'; '.join(channels)} (check spam the first time)"

    def _script_followups(self, session, client: Client, crm, stats: dict, only_lead_id: int | None = None,
                          ignore_wait: bool = False):
        """A: accepted the note, no answer after 2 days.  D: no answer 3 days after the video (once)."""
        tpl = script.templates(client)
        q = select(Lead).where(Lead.client_id == client.id, Lead.script_step.in_(("note", "C")),
                               Lead.paused.is_(False), Lead.needs_human.is_(False), Lead.needs_reply.is_(False),
                               Lead.status.not_in(CLOSED), Lead.channel == "linkedin")
        if only_lead_id is not None:
            q = q.where(Lead.id == only_lead_id)
        for lead in session.execute(q.order_by(Lead.script_step_at)).scalars().all():
            if lead.script_step == "note":
                if not lead.is_connected or lead.last_inbound_at is not None:
                    continue
                wait, step = script.A_AFTER_DAYS, "A"
                since = lead.connected_at or lead.script_step_at
            else:
                if lead.last_inbound_at and lead.script_step_at and lead.last_inbound_at > lead.script_step_at:
                    continue  # they answered after the video; the conversation goes on from there
                wait, step, since = script.D_AFTER_DAYS, "D", lead.script_step_at
            if not ignore_wait and safety.days_since(since) < wait:
                continue
            if not self.linkedin_ready(client) or safety.remaining_cold_messages(session, client) <= 0:
                break
            text = script.fill_name(tpl[step], lead)
            with_video = False
            try:
                if step == "A":
                    text, with_video = self._send_step_a(client, lead, text)
                else:
                    self._send_chat(client, lead, text)
            except LinkedInError as e:
                self._note_li_error(client, e)
                log.warning("Script step %s for lead %s failed: %s", step, lead.id, e)
                continue
            self._record(session, lead, "out", "followup", text)
            self._script_mark(client, lead, "C" if with_video else step)
            if with_video:
                safe(crm.add_tags, lead, [script.TAGS["video"]])
            self._set_status(session, lead, CONTACTED, crm)
            safe(crm.add_note, lead, f"AI script step {step}:\n{text}")
            stats["followups"] += 1
            session.commit()

    def send_test_video(self, lead_id: int, text: str = "", video_only: bool = False) -> str:
        """Demo helper: send the demo video to a test lead right now, with step C's text, the owner's own
        short text (`text`), or nothing but the video (`video_only`, when the message already went)."""
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead or not lead.is_test:
                return "not a test lead"
            client = lead.client
            text = "" if video_only else (text or "").strip() or script.prefill(script.templates(client)["C"], lead)
            if "{" in text:  # step C still has AI placeholders ({program}...): use a short neutral version
                text = "Here it is, a 50-sec video of how it works. Curious what you think?"
            try:
                files = self._demo_video(client)
                text = self._send_video(client, lead, text, files)
            except LinkedInError as e:  # includes SendFailed (video missing / too big)
                self._note_li_error(client, e)
                return f"failed: {e}"
            self._record(session, lead, "out", "video", text)
            if not lead.is_connected:
                lead.is_connected, lead.connected_at = True, utcnow()
            lead.first_contact_at = lead.first_contact_at or utcnow()
            self._script_mark(client, lead, "C")
            crm = self.crm_factory(client)
            self._set_status(session, lead, CONTACTED, crm)
            safe(crm.ensure_contact, lead)
            safe(crm.add_tags, lead, [script.TAGS["video"]])
            safe(crm.add_note, lead, f"TEST - AI sent the demo video ({files[0][0]}):\n{text or '(video only)'}")
            if video_only:
                return ("sent (video as a link - LinkedIn refused the file): " + text) if text else \
                    f"sent (video only, {files[0][0]})"
            how = "video as a link (attachment refused)" if "\n" in text else f"video {files[0][0]}"
            return f"sent (message + {how}): {text}"

    def conversations_digest(self, client_id: int, days: int | None = None, everyone: bool = False) -> tuple[str, int]:
        """All LinkedIn conversations as plain text (newest activity first): people who replied, or with
        everyone=True also those who only got our messages. Returns (text, number of conversations)."""
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client:
                return "client not found", 0
            q = select(Lead).where(Lead.client_id == client_id)
            q = q.where(Lead.last_inbound_at.is_not(None)) if not everyone else \
                q.where(Lead.last_outbound_at.is_not(None))
            if days:
                since = utcnow() - timedelta(days=days)
                q = q.where(func.coalesce(Lead.last_inbound_at, Lead.last_outbound_at) >= since)
            leads = session.execute(q.order_by(func.coalesce(Lead.last_inbound_at, Lead.last_outbound_at).desc())
                                    ).scalars().all()
            label = {"won": "WON", "interested": "INTERESTED (said yes - close them)", "replied": "Replied",
                     "contacted": "Contacted", "invited": "Invited", "lost": "Said no", "opted_out": "Asked to stop"}
            parts = []
            for lead in leads:
                lines = [m for m in lead.messages if m.direction in ("in", "out") and (m.text or m.kind == "video")]
                if not lines:
                    continue
                first = lead.name.split()[0] if lead.name else "Them"
                convo = "\n".join(
                    f"  {first if m.direction == 'in' else 'You (AI)'}: "
                    f"{m.text or ''}{' [+ demo video]' if m.kind == 'video' else ''}".rstrip() for m in lines)
                flags = ", ".join(x for x in ("needs you" if lead.needs_human else "", "test" if lead.is_test else "")
                                  if x)
                parts.append(f"{lead.name} - {label.get(lead.status, lead.status)}{f' ({flags})' if flags else ''}\n"
                             f"  {lead.headline or ''}\n  {lead.profile_url or ''}\n{convo}")
            head = (f"AI Closer - {client.name}: {len(parts)} LinkedIn conversation(s)"
                    f"{f' from the last {days} days' if days else ' so far'}\n"
                    "(Newest first. 'You (AI)' = sent by the AI from your LinkedIn.)\n")
            return head + "\n\n" + ("\n\n".join(parts) if parts else "No conversations yet."), len(parts)

    def send_own_message(self, lead_id: int, text: str) -> str:
        """The owner's own words, sent exactly as written to the lead on LinkedIn (from the client's account).
        The AI stays on for this lead and treats the message as part of the conversation."""
        text = (text or "").strip()
        if not text:
            return "empty message - nothing sent"
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead:
                return "lead not found"
            if lead.status in (LOST, OPTED_OUT):
                return (f"not sent: this lead is '{lead.status}' (said no / stop). If that was a mistake: "
                        f"python -m closer.cli reopen {lead.id}")
            client = lead.client
            if lead.channel == "linkedin" and not lead.chat_id and not lead.is_connected:
                return "not sent: you are not connected with this person on LinkedIn yet"
            try:
                self._send_chat(client, lead, text)
            except LinkedInError as e:
                self._note_li_error(client, e)
                return f"failed: {e}"
            self._record(session, lead, "out", "reply", text)
            lead.needs_reply = False  # answered - the AI won't answer the same message again
            lead.first_contact_at = lead.first_contact_at or utcnow()
            safe(self.crm_factory(client).add_note, lead, f"Owner sent (through the agent):\n{text}")
            return f"sent to {lead.name}: {text}"

    def preview_reply(self, lead_id: int) -> str:
        """What the AI would answer this lead right now (their newest LinkedIn messages included). Nothing is sent
        or saved. The real answer is written again when it is sent, so the words can differ slightly."""
        from types import SimpleNamespace

        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead:
                return "lead not found"
            client = lead.client
            if not script.is_script(client):
                return "preview is available for the script flow only"
            msgs = [SimpleNamespace(direction=m.direction, text=m.text) for m in lead.messages]
            known = {m.external_id for m in lead.messages if m.external_id}
            if lead.chat_id:
                try:
                    chat = self.li.chat_messages(client.unipile_account_id, lead.chat_id)
                except LinkedInError as e:
                    return f"could not read the chat: {e}"
                for m in reversed(chat):  # their newest messages that are not saved yet
                    sent_at = _parse_time(m.get("timestamp"))
                    if (m["is_sender"] or m["is_event"] or not m["text"].strip() or m["id"] in known
                            or (lead.first_contact_at and sent_at and sent_at < lead.first_contact_at)):
                        continue
                    msgs.append(SimpleNamespace(direction="in", text=m["text"]))
            view = SimpleNamespace(name=lead.name, headline=lead.headline, about=lead.about, angle=lead.angle,
                                   messages=msgs)
            last_in = next((m.text for m in reversed(msgs) if m.direction == "in" and m.text), "")
            if not last_in:
                return "they have not written anything yet"
            tpl = {k: script.prefill(v, view) for k, v in script.templates(client).items()}
            people = script.audience(view)[0]
            context, question = (x.format(people=people)
                                 for x in script.STEP_CONTEXT.get(lead.script_step or "", script.STEP_CONTEXT[""]))
            try:
                d = self.brain.decide_script(client, view, context, question, tpl)
            except BrainError as e:
                return f"AI error: {e}"
            what = {"yes": "STOPS and alerts the owner (YES) - no message",
                    "no": "sends the goodbye line and stops for good",
                    "asked_if_ai": "hands the conversation to the owner - no message",
                    "wants_video": "sends this text WITH the demo video"}.get(d.intent, "sends this message")
            if d.intent == "no" and not _DECLINE_RE.search(last_in):
                what = "would hand it to the owner (the AI read 'no' but they did not decline)"
            reply = d.reply if d.intent not in ("yes", "asked_if_ai") else ""
            if d.intent == "no":
                reply = script.fill_name(script.templates(client).get("no", ""), view)
            return (f"Their last message: {last_in}\nAI understands: {d.intent}{' (needs the owner)' if d.needs_human else ''}"
                    f"\nAgent: {what}" + (f"\n\nMessage:\n{reply}" if reply else ""))

    def reopen_lead(self, lead_id: int) -> str:
        """Undo a wrong 'no' / closed status: the conversation continues and the AI answers their last message."""
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead:
                return "lead not found"
            if lead.status not in (LOST, OPTED_OUT):
                return f"lead is '{lead.status}', nothing to reopen"
            crm = self.crm_factory(lead.client)
            lead.paused = lead.needs_human = False
            self._set_status(session, lead, REPLIED, crm, force=True)
            lead.needs_reply = lead.last_inbound_at is not None
            safe(crm.add_note, lead, "Conversation reopened by the owner - the AI continues.")
            last_in = session.execute(select(func.max(Message.id)).where(
                Message.lead_id == lead.id, Message.direction == "in")).scalar_one()
        if not last_in:
            return "reopened (no message from them yet)"
        return f"reopened - AI: {self.respond_to_lead(lead_id, last_in, delay=False)}"

    def script_next_now(self, lead_id: int) -> str:
        """Test helper: play the next timed step (A or D) for a test lead now, without waiting 2-3 days."""
        with session_scope() as session:
            lead = session.get(Lead, lead_id)
            if not lead or not lead.is_test:
                return "not a test lead"
            client = lead.client
            if not script.is_script(client):
                return "this client does not use the script flow (set <id> flow=script)"
            before = lead.script_step
            if before not in ("note", "C"):
                return (f"nothing timed to send now (current step: {before or 'none'}). A follows the note, "
                        "D follows the video.")
            stats = {"followups": 0}
            self._script_followups(session, client, self.crm_factory(client), stats, only_lead_id=lead_id,
                                   ignore_wait=True)
            if not stats["followups"]:
                return "not sent (they already answered, or LinkedIn refused - see the log above)"
            text = session.execute(select(Message.text).where(Message.lead_id == lead_id, Message.direction == "out")
                                   .order_by(Message.id.desc())).scalars().first()
            return f"sent step {lead.script_step}: {text}"

    # ---------------------------------------------------------------- 3. replies
    def handle_inbound(self, msg: InboundMessage) -> tuple[int | None, int | None]:
        """Save an incoming LinkedIn message. Returns (lead_id, message_id) if the AI should answer.
        Every real reply also emails the owner (ALERT_EMAIL) and the client."""
        try:
            return self._handle_inbound(msg)
        finally:
            pending, self.__dict__["_pending_alerts"] = self.__dict__.get("_pending_alerts", []), []
            for key, subject, text, client_email in pending:
                alerts.notify(key, subject, text, client_email=client_email, every_hours=0)

    def _handle_inbound(self, msg: InboundMessage) -> tuple[int | None, int | None]:
        with session_scope() as session:
            client = session.execute(
                select(Client).where(Client.unipile_account_id == msg.account_id)
            ).scalar_one_or_none()
            if not client:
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
            if lead is None and msg.from_self and msg.chat_id:
                # Our own message in a chat we don't know yet - e.g. LinkedIn created the chat when someone
                # accepted our invitation (the chat starts with our invitation note). Find who it's with.
                try:
                    partner = self.li.chat_partner(msg.account_id, msg.chat_id)
                except LinkedInError as e:
                    self._note_li_error(client, e)
                    partner = ""
                if partner:
                    lead = session.execute(
                        select(Lead).where(Lead.client_id == client.id, Lead.provider_id == partner)
                    ).scalar_one_or_none()
            if lead is None:
                # Not one of our leads (the client's normal inbox) - the AI stays out of it.
                return None, None
            if not client.active and not lead.is_test:  # test leads work before the client goes live
                return None, None

            if msg.message_id and session.execute(
                select(Message.id).where(Message.external_id == msg.message_id)
            ).first():
                return None, None  # duplicate webhook

            crm = self.crm_factory(client)
            if msg.from_self or (client.linkedin_provider_id and msg.sender_provider_id == client.linkedin_provider_id):
                # Message sent from the client's account.
                if msg.chat_id and not lead.chat_id:
                    lead.chat_id = msg.chat_id
                if lead.status == INVITED:
                    # LinkedIn opens the chat with our invitation note when the person accepts.
                    lead.is_connected = True
                    lead.connected_at = lead.connected_at or utcnow()
                    if lead.first_contact_at is not None:
                        self._set_status(session, lead, CONTACTED, crm)
                    safe(crm.add_note, lead, "Accepted the LinkedIn connection request.")
                    self._script_accepted(session, client, lead, crm)
                    return None, None
                # If the AI didn't write it (now or earlier), the client took over.
                ours = session.execute(
                    select(Message.text).where(Message.lead_id == lead.id, Message.direction == "out")
                ).scalars().all()
                if not any((t or "").strip() == msg.text.strip() for t in ours):
                    self._record(session, lead, "out", "manual", msg.text, msg.message_id)
                    lead.paused = True
                    safe(crm.add_note, lead, "Client replied manually on LinkedIn - AI paused for this lead.")
                return None, None

            if msg.chat_id and not lead.chat_id:
                lead.chat_id = msg.chat_id
            lead.is_connected = True
            if lead.status == OPTED_OUT or (script.is_script(client) and lead.status == LOST):
                # Said no / stop earlier: keep their message for the record, but the AI never writes again.
                self._record(session, lead, "in", "inbound", msg.text, msg.message_id)
                safe(crm.add_note, lead, f"{lead.name} wrote again after saying no (the AI stays silent):\n{msg.text}")
                return None, None
            first_reply = lead.last_inbound_at is None
            saved = self._record(session, lead, "in", "inbound", msg.text, msg.message_id)
            lead.warm_nudges = 0
            self._set_status(session, lead, REPLIED, crm)
            safe(crm.add_note, lead, f"{lead.name} replied:\n{msg.text}")
            # Email/WhatsApp the owner - sent after this database transaction is saved (see handle_inbound)
            self.__dict__.setdefault("_pending_alerts", []).append((
                f"reply-{lead.id}-{saved.id}", f"New LinkedIn reply from {lead.name}",
                f"{lead.name} ({lead.headline or 'no headline'}) replied on LinkedIn:\n\n\"{msg.text}\"\n\n"
                f"Profile: {lead.profile_url or '-'}\nThe AI handles the conversation; you get another alert if "
                "they say YES. Full conversation: GoHighLevel > this contact > Notes.", client.email))
            if first_reply and script.is_script(client):
                safe(crm.add_tags, lead, [script.TAGS["answered"]])

            if safety.looks_like_opt_out(msg.text):
                if script.is_script(client):
                    self._script_goodbye(session, client, lead)
                self._set_status(session, lead, OPTED_OUT, crm, force=True)
                safe(crm.add_tags, lead, ["opted-out"] + ([script.TAGS["no"]] if script.is_script(client) else []))
                if script.is_script(client):
                    self._record(session, lead, "event", "no", msg.text)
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
            if lead.channel == "linkedin" and safety.remaining_replies(session, client) <= 0:
                return "queued_cap"
            if lead.channel == "linkedin" and not self.linkedin_ready(client):
                return "queued_disconnected"  # answered automatically after the client reconnects

            crm = self.crm_factory(client)
            if lead.channel in ("instagram", "facebook") and safety.days_since(lead.last_inbound_at) >= 23 / 24:
                # Meta only allows business replies within 24 hours of the person's last message
                self._hold_for_human(lead, crm, "", "outside the 24-hour messaging window", "reply")
                return "escalated_window"
            if script.is_script(client):
                return self._script_respond(session, client, lead, crm)
            try:
                decision, text, problems = self._decide_checked(client, lead)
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

            if problems:
                self._hold_for_human(lead, crm, text, f"quality check: {'; '.join(problems)}", "reply")
                return "held_quality"
            if text:
                try:
                    self._send_chat(client, lead, text)
                except LinkedInError as e:
                    self._note_li_error(client, e)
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

    def _decide_checked(self, client: Client, lead: Lead):
        """Claude decides the reply; the text is quality-checked and rewritten once if needed.
        Returns (decision, final_text, remaining_problems)."""
        previous = [m.text for m in lead.messages if m.direction == "out"]
        feedback, decision, text, problems = "", None, "", []
        for _ in range(2):
            decision = self.brain.decide_reply(client, lead, feedback=feedback)
            if decision.needs_human or decision.intent == "asked_if_ai" or not decision.reply.strip():
                return decision, self.fill_link(decision.reply.strip(), lead, force=decision.include_checkout_link), []
            text = self.fill_link(decision.reply.strip(), lead, force=decision.include_checkout_link)
            problems = quality.check_message(text, lead_name=lead.name, channel=lead.channel or "linkedin",
                                             allowed_link=self.tracking_link(lead), previous=previous)
            if not problems:
                return decision, text, []
            feedback = "; ".join(problems)
            log.info("Quality check failed for reply to lead %s: %s", lead.id, feedback)
        return decision, text, problems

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
            self._script_accepted(session, client, lead, crm)
            return True

    def withdraw_off_target_invites(self, client_id: int, apply: bool = False) -> list[str]:
        """Pending connection requests to people clearly outside client.target_locations: list them, and with
        apply=True withdraw them on LinkedIn and close the lead (card -> Lost)."""
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client or not client.target_locations:
                return ["no target locations set for this client"]
            try:
                pending = self.li.sent_invitations(client.unipile_account_id)
            except LinkedInError as e:
                return [f"could not read the sent invitations: {e}"]
            by_user = {p["user_id"]: p for p in pending if p["user_id"]}
            by_public = {p["public_identifier"].lower(): p for p in pending if p["public_identifier"]}
            leads = session.execute(select(Lead).where(Lead.client_id == client.id, Lead.status == INVITED)
                                    ).scalars().all()
            crm = self.crm_factory(client)
            out, done = [], 0
            for lead in leads:
                if lead.is_test or not self.outside_targets(client, lead.location):
                    continue  # test profiles added by the owner are never withdrawn
                req = by_user.get(lead.provider_id) or by_public.get((lead.public_identifier or "").lower())
                if not req:
                    continue  # already accepted / withdrawn / expired
                if not apply:
                    out.append(f"would withdraw: {lead.name} - {lead.location}")
                    continue
                try:
                    self.li.cancel_invitation(client.unipile_account_id, req["id"], force=True)
                except LinkedInError as e:
                    out.append(f"could not withdraw {lead.name}: {e}")
                    continue
                self._set_status(session, lead, LOST, crm, force=True)
                safe(crm.add_note, lead, f"Connection request withdrawn: outside target locations ({lead.location}).")
                out.append(f"withdrawn: {lead.name} - {lead.location}")
                done += 1
                session.commit()
                self.sleep(random.uniform(3, 8))
            if not out:
                out.append(f"all {len(leads)} pending requests are inside {client.target_locations} (or unknown)")
            return out

    def check_accepted(self, client_id: int) -> int:
        """Every 30 min: compare pending invitations with the account's newest connections, so accepted
        requests are noticed even without the Unipile webhook (then the first DM / step A can go out)."""
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client or not client.active or not self.linkedin_ready(client):
                return 0
            pending = session.execute(select(Lead.provider_id, Lead.public_identifier).where(
                Lead.client_id == client.id, Lead.status == INVITED, Lead.is_connected.is_(False),
                Lead.channel == "linkedin")).all()
            account_id = client.unipile_account_id
        if not pending:
            return 0
        try:
            relations = self.li.recent_relations(account_id)
        except LinkedInError as e:
            log.warning("Could not read connections for client %s: %s", client_id, e)
            return 0
        ids = {r["id"] for r in relations if r["id"]}
        public = {r["public_identifier"].lower() for r in relations if r["public_identifier"]}
        found = 0
        for provider_id, public_id in pending:
            if provider_id in ids or (public_id and public_id.lower() in public):
                found += bool(self.handle_accepted(account_id, provider_id))
        if found:
            log.info("check_accepted client=%s: %s new connection(s)", client_id, found)
        return found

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
            if script.is_script(client):
                self._script_followups(session, client, crm, stats)
                log.info("run_followups client=%s %s", client_id, stats)
                return stats

            # Cold follow-ups: contacted, never replied
            cold = session.execute(
                select(Lead).where(Lead.client_id == client.id, Lead.status == CONTACTED,
                                   Lead.last_inbound_at.is_(None), Lead.paused.is_(False),
                                   Lead.needs_human.is_(False)).order_by(Lead.first_contact_at)
            ).scalars().all()
            for lead in cold:
                if lead.channel == "linkedin" and not self.linkedin_ready(client):
                    break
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
                    text = self._checked(lead, lead.channel or "linkedin", "message",
                                         lambda fb: self.brain.write_followup(client, lead, step, len(schedule),
                                                                              int(age), feedback=fb),
                                         force_link=(step == len(schedule)))
                    self._send_chat(client, lead, text)
                except QualityFailed as q:
                    self._hold_for_human(lead, crm, q.text, f"quality check: {q}", f"follow-up {step}")
                    continue
                except (BrainError, LinkedInError) as e:
                    self._note_li_error(client, e)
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
                if lead.channel in ("instagram", "facebook"):
                    continue  # Meta only allows messages within 24h of the person's last message
                if not (lead.last_outbound_at and lead.last_inbound_at and lead.last_outbound_at > lead.last_inbound_at):
                    continue
                quiet_days = safety.days_since(lead.last_outbound_at)
                if quiet_days < s.warm_nudge_after_days * (lead.warm_nudges + 1):
                    continue
                if safety.remaining_cold_messages(session, client) <= 0:
                    break
                try:
                    text = self._checked(lead, lead.channel or "linkedin", "message",
                                         lambda fb: self.brain.write_nudge(client, lead, int(quiet_days), feedback=fb))
                    self._send_chat(client, lead, text)
                except QualityFailed as q:
                    self._hold_for_human(lead, crm, q.text, f"quality check: {q}", "check-in")
                    continue
                except (BrainError, LinkedInError) as e:
                    self._note_li_error(client, e)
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

        # Which lead source brings replies? (all time, so it's meaningful early on)
        best = {}
        rows = session.execute(
            select(Lead.source_type, func.count(Lead.id),
                   func.count(Lead.last_inbound_at))
            .where(Lead.client_id == client.id, Lead.first_contact_at.is_not(None))
            .group_by(Lead.source_type)).all()
        for source_type, contacted, replied in rows:
            best[source_type or "other"] = f"{replied}/{contacted} replied ({round(100 * replied / contacted) if contacted else 0}%)"

        guarantee = {}
        if client.live_since:
            live_days = (utcnow() - client.live_since).days
            first_month_sales = count_leads(Lead.status == WON, Lead.updated_at >= client.live_since,
                                            Lead.updated_at < client.live_since + timedelta(days=30))
            guarantee = {"days_live": live_days, "sales_in_first_30_days": first_month_sales,
                         "next_month_free": live_days >= 30 and first_month_sales == 0}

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
            "reply_rate_by_source": best,
            "replies_by_channel": dict(session.execute(
                select(Lead.channel, func.count(func.distinct(Message.lead_id)))
                .join(Message, Message.lead_id == Lead.id)
                .where(Lead.client_id == client.id, Message.direction == "in", Message.created_at >= since)
                .group_by(Lead.channel)).all()),
            "first_month_guarantee": guarantee,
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

    def daily_numbers(self, session, client: Client) -> dict:
        """Today's numbers (client's local day) for the script flow's daily report."""
        since = safety.start_of_local_day_utc(client)

        def msgs(direction, kind):
            return session.execute(select(func.count(Message.id)).where(
                Message.client_id == client.id, Message.direction == direction, Message.kind == kind,
                Message.created_at >= since)).scalar_one()
        answered = session.execute(select(func.count(func.distinct(Message.lead_id))).where(
            Message.client_id == client.id, Message.direction == "in", Message.created_at >= since)).scalar_one()
        return {"invites_sent": msgs("out", "invite"), "accepted": msgs("event", "accepted"),
                "answered": answered, "videos_sent": msgs("out", "video"),
                "yes": msgs("event", "yes"), "no": msgs("event", "no")}

    def daily_report(self, client_id: int, send: bool = True) -> str:
        """Every day at DAILY_REPORT_HOUR (client's time): invites, accepted, answered, videos, YES, NO."""
        with session_scope() as session:
            client = session.get(Client, client_id)
            if not client:
                return "client not found"
            n = self.daily_numbers(session, client)
            day = safety.local_now(client).strftime("%a %d %b")
            yes_leads = session.execute(select(Lead.name).join(Message, Message.lead_id == Lead.id).where(
                Message.client_id == client.id, Message.direction == "event", Message.kind == "yes",
                Message.created_at >= safety.start_of_local_day_utc(client))).scalars().all()
            text = (f"AI Closer - {client.name} - {day}\n\n"
                    f"Invites sent: {n['invites_sent']}\nAccepted: {n['accepted']}\nAnswered: {n['answered']}\n"
                    f"Videos sent: {n['videos_sent']}\nYES: {n['yes']}\nNO: {n['no']}\n"
                    + (f"\nSaid YES today (close them!): {', '.join(yes_leads)}\n" if yes_leads else "")
                    + ("\n(Test mode - DRY_RUN is on, only test leads get real messages.)" if self.settings.dry_run
                       else ""))
            if send:
                alerts.send_email([client.email or self.settings.alert_email],
                                  f"AI Closer daily report - {day}", text)
                alerts.send_whatsapp(text)
                safe(dcl_note, client.dcl_contact_id, text)
            return text

    def daily_reports_due(self) -> int:
        """Hourly job: send the daily report to script-flow clients whose local time is DAILY_REPORT_HOUR."""
        sent = 0
        for client_id in self.active_client_ids():
            with session_scope() as session:
                client = session.get(Client, client_id)
                due = script.is_script(client) and safety.local_now(client).hour == self.settings.daily_report_hour
            if due:
                self.daily_report(client_id)
                sent += 1
        return sent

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
