"""The client's fixed message script ("script" flow), used instead of free selling when Client.flow == "script".

    note  day 1, connection request note (max 200 characters)          -> tag invited
    A     accepted but no answer after 2 days (or right after accepting
          when LinkedIn refused the note)                              -> tag accepted when they accept
    B     they answered A's question: one line about their answer + pitch + "can I send a 50-sec video?"
    C     they said yes to the video: text + the demo video file        -> tag video-sent
    D     no answer 3 days after C, only once

    YES (hold a spot / want it / price question) -> the bot stops for that person, tag yes, alert the client now
    NO -> stop for good, tag no.    Other questions -> short answer, then back to the current step's question.
    Never any payment link.

Claude only fills {Name}, {offer}, {topic} and B's one line; every other word comes from the templates.
A client can replace any template with `Client.script` (JSON: {"note": "...", "A": "...", ...}).
"""

from .models import Client, Lead

DEFAULT_SCRIPT = {
    "note": ("Hi {Name}, saw your {offer}. Quick question: where do most of your students come from right now? "
             "I work on an AI that brings course creators new students."),
    "A": "Thanks for connecting, {Name}. Quick question: where do most of your students or clients come from right now?",
    "B": ("Makes sense. [one line about their answer] That's why I built an AI that finds people on LinkedIn who are "
          "already into {topic}, messages them from your profile, and follows up until they enroll or say no. You "
          "don't write anything. I'm starting with 10 creators at $147/month. Can I send you a 50-sec video of how "
          "it works?"),
    "C": ("Here it is. Curious what you think - could something like this help fill your course? If it looks useful, "
          "I can hold one of the 10 founding spots for you."),
    "D": "Hey {Name}, did you get a chance to watch it? Would 2-3 extra students a month be worth $147 to you?",
}

A_AFTER_DAYS = 2      # accepted, no answer -> A
D_AFTER_DAYS = 3      # no answer after the video -> D (once)

# What we last asked, per step, so off-script answers can steer back to it
STEP_CONTEXT = {
    "": ("We asked where most of their students or clients come from.",
         "where do most of your students or clients come from right now?"),
    "B": ("We explained the AI and asked if we can send a 50-second video of how it works.",
          "can I send you the 50-sec video of how it works?"),
    "C": ("We sent the demo video and asked if something like this could help fill their course.",
          "could something like this help fill your course?"),
}
STEP_CONTEXT["note"] = STEP_CONTEXT["A"] = STEP_CONTEXT[""]
STEP_CONTEXT["D"] = STEP_CONTEXT["C"]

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
    """Steps A and D only need the first name - no AI call."""
    return template.replace("{Name}", first_name(lead))
