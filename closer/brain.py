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
    fit: int = Field(description="1-10 match with the ideal buyer")
    intent: int = Field(description="1-10 interest shown right now")
    score: int = Field(description="1-10 overall")
    reason: str = Field(description="one short sentence")
    angle: str = Field(description="personal hook for the first message; empty if score < 7")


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


ScriptIntent = Literal["answered", "wants_video", "yes", "no", "question", "asked_if_ai", "other"]


class ScriptDecision(BaseModel):
    intent: ScriptIntent
    reply: str = Field(description="message to send; empty for yes / no / asked_if_ai")
    needs_human: bool
    human_reason: str = Field(description="why the client should take over; empty if needs_human is false")


class SampleLead(BaseModel):
    name: str
    headline: str
    location: str
    signal: str


class SampleLeads(BaseModel):
    leads: list[SampleLead]


class BrainError(Exception):
    """Claude could not produce a usable answer (refusal, truncation, API error)."""


def _fix(feedback: str) -> str:
    """Appended when a draft failed the quality check (see quality.py)."""
    return f"\n\nYour previous draft was rejected by the quality check: {feedback}\nWrite it again." if feedback else ""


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
            f"Location: {p.get('location','')}\nAbout: {p.get('about','') or '-'}\n"
            f"Found via: {p.get('source','')}\nSignal: {p.get('signal','') or 'none'}\n</profile>"
            for p in profiles
        )
        rule = prompts.INTENT_SELLERS if (client.lead_mode or "") == "sellers" else prompts.INTENT_ENGAGED
        places = (client.target_locations or "").strip()
        location_rule = (f"\n- location: the client only wants people based in: {places}. If a person's location is "
                         "clearly somewhere else, give score 1-2 and say so in the reason. If the location is "
                         "missing, judge from the rest of the profile." if places else "")
        out: ScoreBatch = self._ask(client, prompts.SCORE_TASK.format(profiles=text, intent_rule=rule,
                                                                      location_rule=location_rule), ScoreBatch,
                                    effort="low", max_tokens=8000)
        return {s.profile_id: s for s in out.scores}

    def write_opener(self, client: Client, lead: Lead, as_invite_note: bool, feedback: str = "") -> str:
        length_rule = (
            f"This goes in a LinkedIn connection request note: MAXIMUM {get_settings().invite_note_max_chars - 10} "
            "characters including spaces (LinkedIn rejects longer notes). One or two short sentences."
            if as_invite_note
            else "1-2 short sentences, under 220 characters."
        )
        task = prompts.OPENER_TASK.format(
            length_rule=length_rule, name=lead.name, headline=lead.headline, location=lead.location,
            about=lead.about or "-", source=lead.source, signal=lead.intent_signal or "none",
            angle=lead.angle or "none",
        )
        return self._ask(client, task + _fix(feedback), WrittenMessage).message.strip()

    def write_followup(self, client: Client, lead: Lead, step: int, total: int, days: int, feedback: str = "") -> str:
        rule = prompts.FOLLOWUP_LAST_RULE if step == total else prompts.FOLLOWUP_MIDDLE_RULE
        task = prompts.FOLLOWUP_TASK.format(
            step=step, total=total, days=days, stage_rule=rule, name=lead.name, headline=lead.headline,
            history=format_history(lead, client),
        )
        return self._ask(client, task + _fix(feedback), WrittenMessage).message.strip()

    def write_nudge(self, client: Client, lead: Lead, days: int, feedback: str = "") -> str:
        task = prompts.NUDGE_TASK.format(days=days, name=lead.name, headline=lead.headline, history=format_history(lead, client))
        return self._ask(client, task + _fix(feedback), WrittenMessage).message.strip()

    def decide_reply(self, client: Client, lead: Lead, feedback: str = "") -> ReplyDecision:
        channel = lead.channel or "linkedin"
        task = prompts.REPLY_TASK.format(
            name=lead.name, headline=lead.headline, status=lead.status, history=format_history(lead, client),
            channel=channel, channel_rule=prompts.CHANNEL_RULES.get(channel, prompts.CHANNEL_RULES["linkedin"]),
        )
        return self._ask(client, task + _fix(feedback), ReplyDecision, effort="medium")

    def write_script_note(self, client: Client, lead: Lead, template: str, feedback: str = "") -> str:
        task = prompts.SCRIPT_NOTE_TASK.format(
            template=template, max_chars=get_settings().invite_note_max_chars, name=lead.name,
            headline=lead.headline, about=lead.about or "-", signal=lead.intent_signal or "none")
        return self._ask(client, task + _fix(feedback), WrittenMessage, effort="low").message.strip()

    def decide_script(self, client: Client, lead: Lead, step_context: str, next_question: str, templates: dict,
                      feedback: str = "") -> ScriptDecision:
        task = prompts.SCRIPT_REPLY_TASK.format(
            step_context=step_context, next_question=next_question, template_b=templates["B"],
            template_c=templates["C"], name=lead.name, headline=lead.headline, history=format_history(lead, client))
        return self._ask(client, task + _fix(feedback), ScriptDecision, effort="medium")

    def sample_leads(self, client: Client, count: int) -> list[SampleLead]:
        out: SampleLeads = self._ask(client, prompts.SAMPLE_LEADS_TASK.format(count=count), SampleLeads, effort="low")
        return out.leads[:count]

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
            text = f"{p.get('headline','')} {p.get('about','')}".lower()
            fit = 8 if any(w in text for k in keywords for w in k.split() if len(w) > 2) else 4
            intent = 9 if p.get("source_type") in ("post_comment", "post_author") else 6 if p.get("signal") else 3
            score = round(fit * 0.6 + intent * 0.4)
            angle = p.get("signal", "")[:80] or p.get("headline", "")[:80]
            out[p["id"]] = ScoredProfile(profile_id=p["id"], fit=fit, intent=intent, score=score,
                                         reason="keyword match" if fit > 5 else "weak match", angle=angle)
        return out

    def write_opener(self, client, lead, as_invite_note, feedback=""):
        first = (lead.name or "there").split()[0]
        if lead.source_type in ("post_comment", "post_author"):
            return f"Hi {first}, saw your comment about this topic - really relatable. What's been the hardest part so far?"
        if lead.source_type == "post_reaction":
            return f"Hi {first}, looks like we follow the same conversations about this. How are you finding it so far?"
        return f"Hi {first}, saw your work as {lead.headline[:60]}. Curious - what's your biggest challenge with this right now?"

    def write_followup(self, client, lead, step, total, days, feedback=""):
        first = (lead.name or "there").split()[0]
        if step == total:
            return f"Last note from me, {first}: if you ever want to look at the program, it's here: {prompts.CHECKOUT_PLACEHOLDER}"
        return f"Hi {first}, quick follow-up #{step} - happy to share a tip if useful?"

    def write_nudge(self, client, lead, days, feedback=""):
        return "Just checking in - any other questions I can answer?"

    def decide_reply(self, client, lead, feedback=""):
        last_in = next((m.text for m in reversed(lead.messages) if m.direction == "in"), "").lower()
        if any(w in last_in for w in ("bot", " ai", "robot", "automated")):
            return ReplyDecision(intent="asked_if_ai", reply="", include_checkout_link=False, needs_human=True,
                                 human_reason="Asked if this is AI")
        if any(w in last_in for w in ("stop", "not interested", "unsubscribe")):
            return ReplyDecision(intent="opt_out", reply="Understood, I won't message again. All the best!",
                                 include_checkout_link=False, needs_human=False, human_reason="")
        if any(w in last_in for w in ("price", "cost", "how much", "join", "sign up", "buy")):
            return ReplyDecision(intent="interested", reply=f"Sure, all details and the price are here: {prompts.CHECKOUT_PLACEHOLDER}",
                                 include_checkout_link=True, needs_human=False, human_reason="")
        if "bought" in last_in or "purchased" in last_in:
            return ReplyDecision(intent="bought", reply="Amazing, welcome aboard!", include_checkout_link=False,
                                 needs_human=False, human_reason="")
        return ReplyDecision(intent="question", reply="Thanks for replying! What made you curious about this?",
                             include_checkout_link=False, needs_human=False, human_reason="")

    @staticmethod
    def _fill(template: str) -> str:
        import re
        words = {"topic": "AI for managers", "program": "AI cohort", "what they use now": "referrals",
                 "1 line about their answer": "Referrals are great"}
        return re.sub(r"\{([^{}]+)\}", lambda m: words.get(m.group(1).strip(), "your course"), template)

    def write_script_note(self, client, lead, template, feedback=""):
        first = (lead.name or "there").split()[0]
        return self._fill(template.replace("{Name}", first))[:200]

    def decide_script(self, client, lead, step_context, next_question, templates, feedback=""):
        last_in = next((m.text for m in reversed(lead.messages) if m.direction == "in"), "").lower()
        first = (lead.name or "there").split()[0]

        def d(intent, reply=""):
            return ScriptDecision(intent=intent, reply=reply, needs_human=False, human_reason="")
        if any(w in last_in for w in ("bot", " ai?", "robot", "automated")):
            return ScriptDecision(intent="asked_if_ai", reply="", needs_human=True, human_reason="Asked if this is AI")
        if any(w in last_in for w in ("hold", "price", "how much", "sign me up", "i'm in", "want it", "email",
                                      "phone", "call")):
            return d("yes")
        if any(w in last_in for w in ("not interested", "no thanks", "not for me")):
            return d("no")
        if any(w in last_in for w in ("send it", "sure", "yes", "ok")):
            return d("wants_video", self._fill(templates["C"]))
        if "?" in last_in:
            return d("question", f"Good one. It runs from your own LinkedIn. {next_question[0].upper()}{next_question[1:]}")
        return d("answered", self._fill(templates["B"].replace("{Name}", first)))

    def sample_leads(self, client, count):
        return [SampleLead(name="Maria Lopez", headline="Founder, AI Skills Academy | Cohort courses for managers",
                           location="Austin", signal="Commented: Filling my next cohort is the hardest part.")][:count]

    def weekly_summary(self, client, stats):
        return f"This week the AI sent {stats.get('messages_sent', 0)} messages and got {stats.get('replies', 0)} replies."


def get_brain():
    s = get_settings()
    if s.fake_ai or not s.anthropic_api_key:
        if not s.fake_ai:
            log.warning("ANTHROPIC_API_KEY not set - using FakeBrain (canned answers).")
        return FakeBrain()
    return ClaudeBrain()
