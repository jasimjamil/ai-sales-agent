"""The AI brain: every Claude call lives here.

ClaudeBrain calls the Claude API with structured outputs (validated JSON).
FakeBrain returns canned answers so you can test the whole system without an API key (FAKE_AI=true).
"""

import logging
from typing import Literal

from pydantic import BaseModel, Field

from . import prompts
from .config import get_settings
from .models import Client, Lead

log = logging.getLogger(__name__)

Intent = Literal["interested", "question", "objection", "not_interested", "opt_out", "asked_if_ai", "bought", "other"]


# ---------- Structured output shapes ---------------------------------------
class ScoredProfile(BaseModel):
    profile_id: str
    score: int = Field(description="1-10")
    reason: str = Field(description="one short sentence")


class ScoreBatch(BaseModel):
    scores: list[ScoredProfile]


class WrittenMessage(BaseModel):
    message: str


class ReplyDecision(BaseModel):
    intent: Intent
    reply: str = Field(description="message to send; may be empty for opt_out")
    include_checkout_link: bool
    needs_human: bool
    human_reason: str = Field(description="why the client should take over; empty if needs_human is false")


class BrainError(Exception):
    """Claude could not produce a usable answer (refusal, truncation, API error)."""


def format_history(lead: Lead, client: Client, limit: int = 20) -> str:
    lines = []
    convo = [m for m in lead.messages if m.direction in ("in", "out") and m.text]
    for m in convo[-limit:]:
        who = client.name if m.direction == "out" else lead.name or "Them"
        lines.append(f"{who}: {m.text}")
    return "\n".join(lines) or "(no messages yet)"


# ---------- Real Claude -----------------------------------------------------
class ClaudeBrain:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        import anthropic

        s = get_settings()
        self._anthropic = anthropic
        self.client = anthropic.Anthropic(api_key=api_key or s.anthropic_api_key or None, max_retries=3)
        self.model = model or s.claude_model

    def _ask(self, client: Client, task: str, schema: type[BaseModel], effort: str = "medium", max_tokens: int = 4000):
        try:
            response = self.client.beta.messages.parse(
                model=self.model,
                max_tokens=max_tokens,
                # If Claude declines on safety grounds, the API retries on a fallback model automatically.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                # The system prompt is identical for every call of this client -> cached.
                system=[{"type": "text", "text": prompts.system_prompt(client), "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": task}],
                output_config={"effort": effort},
                output_format=schema,
            )
        except self._anthropic.APIStatusError as e:
            raise BrainError(f"Claude API error {e.status_code}: {e.message}") from e
        except self._anthropic.APIConnectionError as e:
            raise BrainError(f"Could not reach Claude API: {e}") from e

        if response.stop_reason == "refusal":
            raise BrainError("Claude declined this request")
        if response.stop_reason == "max_tokens" or response.parsed_output is None:
            raise BrainError(f"No usable answer (stop_reason={response.stop_reason})")
        return response.parsed_output

    def score_leads(self, client: Client, profiles: list[dict]) -> dict[str, ScoredProfile]:
        if not profiles:
            return {}
        text = "\n\n".join(
            f"<profile id=\"{p['id']}\">\nName: {p.get('name','')}\nHeadline: {p.get('headline','')}\n"
            f"Location: {p.get('location','')}\nFound via: {p.get('source','')}\n</profile>"
            for p in profiles
        )
        out: ScoreBatch = self._ask(client, prompts.SCORE_TASK.format(profiles=text), ScoreBatch, effort="low", max_tokens=8000)
        return {s.profile_id: s for s in out.scores}

    def write_opener(self, client: Client, lead: Lead, as_invite_note: bool) -> str:
        length_rule = (
            "This goes in a LinkedIn connection request note: MAXIMUM 280 characters."
            if as_invite_note
            else "Maximum 3 short sentences."
        )
        task = prompts.OPENER_TASK.format(
            length_rule=length_rule, name=lead.name, headline=lead.headline, location=lead.location, source=lead.source
        )
        return self._ask(client, task, WrittenMessage).message.strip()

    def write_followup(self, client: Client, lead: Lead, step: int, total: int, days: int) -> str:
        rule = prompts.FOLLOWUP_LAST_RULE if step == total else prompts.FOLLOWUP_MIDDLE_RULE
        task = prompts.FOLLOWUP_TASK.format(
            step=step, total=total, days=days, stage_rule=rule, name=lead.name, headline=lead.headline,
            history=format_history(lead, client),
        )
        return self._ask(client, task, WrittenMessage).message.strip()

    def write_nudge(self, client: Client, lead: Lead, days: int) -> str:
        task = prompts.NUDGE_TASK.format(days=days, name=lead.name, headline=lead.headline, history=format_history(lead, client))
        return self._ask(client, task, WrittenMessage).message.strip()

    def decide_reply(self, client: Client, lead: Lead) -> ReplyDecision:
        task = prompts.REPLY_TASK.format(
            name=lead.name, headline=lead.headline, status=lead.status, history=format_history(lead, client)
        )
        return self._ask(client, task, ReplyDecision, effort="medium")

    def weekly_summary(self, client: Client, stats: dict) -> str:
        lines = "\n".join(f"{k}: {v}" for k, v in stats.items())
        return self._ask(client, prompts.REPORT_TASK.format(stats=lines), WrittenMessage, effort="low").message.strip()


# ---------- Fake brain for testing -----------------------------------------
class FakeBrain:
    """Deterministic answers. Lets you run the full flow with no API key."""

    def score_leads(self, client, profiles):
        out = {}
        keywords = [k.strip().lower() for k in (client.search_keywords or "").split(",") if k.strip()]
        for p in profiles:
            text = f"{p.get('headline','')} {p.get('name','')}".lower()
            hit = any(w in text for k in keywords for w in k.split())
            score = 8 if hit else 4
            out[p["id"]] = ScoredProfile(profile_id=p["id"], score=score, reason="keyword match" if hit else "no match")
        return out

    def write_opener(self, client, lead, as_invite_note):
        first = (lead.name or "there").split()[0]
        return f"Hi {first}, saw your work as {lead.headline[:60]}. Curious - what's your biggest challenge with this right now?"

    def write_followup(self, client, lead, step, total, days):
        first = (lead.name or "there").split()[0]
        if step == total:
            return f"Last note from me, {first}: if you ever want to look at the program, it's here: {prompts.CHECKOUT_PLACEHOLDER}"
        return f"Hi {first}, quick follow-up #{step} - happy to share a tip if useful?"

    def write_nudge(self, client, lead, days):
        return "Just checking in - any other questions I can answer?"

    def decide_reply(self, client, lead):
        last_in = next((m.text for m in reversed(lead.messages) if m.direction == "in"), "").lower()
        if any(w in last_in for w in ("bot", " ai", "robot", "automated")):
            return ReplyDecision(intent="asked_if_ai", reply="", include_checkout_link=False, needs_human=True,
                                 human_reason="Asked if this is AI")
        if any(w in last_in for w in ("stop", "not interested", "unsubscribe")):
            return ReplyDecision(intent="opt_out", reply="Understood, I won't message again. All the best!",
                                 include_checkout_link=False, needs_human=False, human_reason="")
        if any(w in last_in for w in ("price", "cost", "how much", "join", "sign up", "buy")):
            return ReplyDecision(intent="interested", reply=f"Great question! All details and the price are here: {prompts.CHECKOUT_PLACEHOLDER}",
                                 include_checkout_link=True, needs_human=False, human_reason="")
        if "bought" in last_in or "purchased" in last_in:
            return ReplyDecision(intent="bought", reply="Amazing, welcome aboard!", include_checkout_link=False,
                                 needs_human=False, human_reason="")
        return ReplyDecision(intent="question", reply="Thanks for replying! What made you curious about this?",
                             include_checkout_link=False, needs_human=False, human_reason="")

    def weekly_summary(self, client, stats):
        return f"This week the AI sent {stats.get('messages_sent', 0)} messages and got {stats.get('replies', 0)} replies."


def get_brain():
    s = get_settings()
    if s.fake_ai or not s.anthropic_api_key:
        if not s.fake_ai:
            log.warning("ANTHROPIC_API_KEY not set - using FakeBrain (canned answers).")
        return FakeBrain()
    return ClaudeBrain()
