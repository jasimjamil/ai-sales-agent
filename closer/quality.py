"""Quality guard: every AI message is checked by code before it is sent.

One embarrassing message ("Hi [Name]", a made-up link, "As an AI...") can lose a client, so a draft
that fails is rewritten once with the problems explained, and if it still fails it is NOT sent:
the conversation goes to the client (tag needs-human) with the draft as a suggestion.
"""

import re

from .config import get_settings

# Max characters per channel (LinkedIn invite notes are hard-limited to 300 by LinkedIn)
LIMITS = {"invite": 300, "linkedin": 1300, "instagram": 1000, "facebook": 1500, "email": 4000}

PLACEHOLDER_RE = re.compile(
    r"\[[^\]\n]{1,40}\]|\{[^}\n]{1,40}\}|<(?:name|first ?name|company|link|your[^>]{0,20})>|\b(?:insert|todo|lorem ipsum|xxx)\b",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://[^\s)>\]]+|www\.[^\s)>\]]+", re.IGNORECASE)
GREETING_RE = re.compile(r"^\s*(?:hi|hey|hello|dear)\s+([A-Za-zÀ-ÿ'-]+)", re.IGNORECASE)
BANNED = [
    "as an ai", "i am an ai", "i'm an ai", "language model", "i am a bot", "i'm a bot", "i am not a human",
    "guaranteed results", "100% guaranteed", "act now", "limited time offer", "don't miss out",
    "dear sir", "dear madam", "to whom it may concern", "i hope this message finds you well",
]


def check_message(text: str, *, lead_name: str = "", channel: str = "linkedin", kind: str = "message",
                  allowed_link: str = "", previous: list[str] | None = None) -> list[str]:
    """Return a list of problems (empty = OK to send)."""
    problems = []
    text = (text or "").strip()
    if not text:
        return ["the message is empty"]

    limit = get_settings().invite_note_max_chars if kind == "invite" else LIMITS.get(channel, LIMITS["linkedin"])
    if len(text) > limit:
        problems.append(f"it is {len(text)} characters; the limit is {limit}")

    m = PLACEHOLDER_RE.search(text)
    if m:
        problems.append(f"it contains a placeholder '{m.group(0)}' - write the real words")

    base = get_settings().public_base_url.rstrip("/")
    for url in URL_RE.findall(text):
        if not (allowed_link and url.startswith(allowed_link)) and not url.startswith(f"{base}/go/"):
            problems.append(f"it contains a link that isn't the checkout link ({url[:60]}) - remove it")

    lower = text.lower()
    for phrase in BANNED:
        if phrase in lower:
            problems.append(f"it uses the phrase '{phrase}'")

    first = (lead_name or "").split(" ")[0].strip().lower()
    g = GREETING_RE.match(text)
    if g and first and len(first) > 1 and g.group(1).lower() not in (first, "there", "all", "again"):
        problems.append(f"it greets '{g.group(1)}' but the person's name is '{lead_name.split(' ')[0]}'")

    for old in previous or []:
        if old and old.strip().lower() == lower:
            problems.append("it repeats an earlier message word for word")
            break
    return problems
