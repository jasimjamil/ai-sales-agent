"""The client's fixed message script ("script" flow), used instead of free selling when Client.flow == "script".

    The client's message order (DCL, Dec 2026):
    note  day 1, connection request note (max 200 characters)          -> tag invited
    A     accepted but no answer after 2 days (or right after accepting
          when LinkedIn refused the note)                              -> tag accepted when they accept
    B     they answered A's question: one line about their answer + pitch + "can I send a 50-sec video?"
    C     they said yes to the video: text + the demo video file        -> tag video-sent
    D     no answer 3 days after C, only once

    YES (hold a spot / want it / price question) -> the bot stops for that person, tag yes, alert the client now
    NO / STOP -> "Thank you, {Name}. All the best!", then stop for good, tag no.
    Other questions -> short answer, then back to the current step's question.
    Never any payment link.

Code fills {Name} and {students / clients} / {course creators / coaches} (course sellers = students + course
creators, coaches/consultants = clients + coaches, never both); Claude fills {topic}, {program},
{what they use now} and B's first line. Every other word comes from the templates.
A client can replace any template with `Client.script` (JSON: {"note": "...", "A": "...", ...}).
"""

import re

from .models import Client, Lead

DEFAULT_SCRIPT = {
    # 1. Invite note (max 200 characters). No video.
    "note": ("Hi {Name}, saw your {topic}. Quick question: where do most of your {students / clients} come from "
             "right now? I work on an AI that brings {course creators / coaches} new {students / clients}."),
    # 2. Accepted, no reply after 2 days. No video.
    "A": "Thanks for connecting, {Name}. Quick question: where do most of your {students / clients} come from right now?",
    # 3. They answer: Claude writes the first line from their answer, then the offer. No video - ask first.
    "B": ("{1 line about their answer}. The catch is it only grows as fast as your current {students / clients} talk. "
          "That's why I built an AI that finds people on LinkedIn who already want {topic}, messages them from your "
          "profile, and follows up until they buy or say no. You don't write anything. I'm starting with 10 spots at "
          "$147/month. Can I send you a 50-sec video of how it works?"),
    # 4. They say yes to the video: the video + this text.
    "C": ("Here it is. For your {program}, it would find people on LinkedIn who are already posting about wanting "
          "{topic}, start the conversation from your profile, and follow up until they buy. It works alongside your "
          "{what they use now}, not instead of it. I'm keeping the first 10 spots at $147/month, locked for life, and "
          "I handle the whole setup. Want me to hold one for you?"),
    # 5. No reply 3 days after the video: one time only, then stop.
    "D": "Hey {Name}, did you get a chance to watch it? Curious what you think.",
    # They say no / stop: this line, then the bot stops forever.
    "no": "Thank you, {Name}. All the best!",
}

A_AFTER_DAYS = 2      # accepted, no answer -> A
D_AFTER_DAYS = 3      # no answer after the video -> D (once)

# What we last asked, per step, so off-script answers can steer back to it ({people} = students / clients)
STEP_CONTEXT = {
    "": ("We asked where most of their {people} come from.",
         "where do most of your {people} come from right now?"),
    "B": ("We explained the AI and asked if we can send a 50-second video of how it works.",
          "can I send you the 50-sec video of how it works?"),
    "C": ("We sent the demo video and asked if they want us to hold one of the 10 spots ($147/month) for them.",
          "want me to hold one of the 10 spots for you?"),
}
STEP_CONTEXT["note"] = STEP_CONTEXT["A"] = STEP_CONTEXT[""]
STEP_CONTEXT["D"] = STEP_CONTEXT["C"]

_COACH_WORDS = ("coach", "consult", "mentor", "advisor", "adviser", "therapist", "strategist", "fractional")
_COURSE_WORDS = ("course", "cohort", "instructor", "educator", "academy", "bootcamp", "teach", "trainer",
                 "curriculum", "school", "masterclass", "maven")
_PEOPLE_RE = re.compile(r"\{\s*students\s*/\s*clients\s*\}", re.IGNORECASE)
_SELLERS_RE = re.compile(r"\{\s*course creators\s*/\s*coaches\s*\}", re.IGNORECASE)


def audience(lead: Lead) -> tuple[str, str]:
    """('students', 'course creators') for people who sell a course/cohort, ('clients', 'coaches') for coaches and
    consultants. Never both. Decided from the headline first, then the about section."""
    for text in ((lead.headline or "").lower(), f"{lead.about or ''} {lead.angle or ''}".lower()):
        course = any(w in text for w in _COURSE_WORDS)
        coach = any(w in text for w in _COACH_WORDS)
        if coach and not course:
            return "clients", "coaches"
        if course:
            return "students", "course creators"
    return "students", "course creators"


def prefill(template: str, lead: Lead) -> str:
    """Fill what code knows for sure: the first name and students/clients + course creators/coaches. The AI fills
    the rest ({topic}, {program}, {what they use now}, the line about their answer)."""
    people, sellers = audience(lead)
    return _SELLERS_RE.sub(sellers, _PEOPLE_RE.sub(people, template)).replace("{Name}", first_name(lead))


TAGS = {"invited": "invited", "accepted": "accepted", "answered": "answered", "video": "video-sent",
        "yes": "yes", "no": "no"}


def video_with_first_dm(client: Client | None) -> bool:
    """Option (Client.script {"video_with_first_dm": true}): attach the demo video to the first DM after they
    accept (step A) instead of offering it in B. The lead then continues from the 'after the video' step."""
    return bool(client and isinstance(client.script, dict) and client.script.get("video_with_first_dm"))


def is_script(client: Client | None) -> bool:
    return bool(client and (client.flow or "sales") == "script")


def templates(client: Client) -> dict:
    return {**DEFAULT_SCRIPT, **{k: v for k, v in (client.script or {}).items() if v and isinstance(v, str)}}


def first_name(lead: Lead) -> str:
    name = (lead.name or "").split()
    return name[0].strip(",.") if name else "there"


def fill_name(template: str, lead: Lead) -> str:
    """Steps A, D and the 'no' line only need the name and students/clients - no AI call."""
    return prefill(template, lead)
