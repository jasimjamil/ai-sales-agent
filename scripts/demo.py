"""Full walkthrough in test mode - no accounts needed.

    python scripts/demo.py            # canned AI answers (no API key)
    python scripts/demo.py --real-ai  # real Claude (needs ANTHROPIC_API_KEY in .env)

Nothing is sent to LinkedIn or GoHighLevel. It shows, step by step, what the agent does
for one client: find leads -> first messages -> a lead replies -> AI answers with the
checkout link -> click tracked -> follow-ups for people who didn't reply -> weekly report.
"""

import os
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DEMO_DB = ROOT / "demo.db"
if DEMO_DB.exists():
    DEMO_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{DEMO_DB}"
os.environ["DRY_RUN"] = "true"
os.environ["IGNORE_HOURS"] = "true"
os.environ["FAKE_AI"] = "false" if "--real-ai" in sys.argv else "true"
os.environ["UNIPILE_API_KEY"] = ""  # use demo LinkedIn profiles

import json  # noqa: E402

from closer.db import init_db, session_scope, utcnow  # noqa: E402
from closer.engine import Engine, InboundMessage  # noqa: E402
from closer.models import Client, Lead  # noqa: E402


def title(t):
    print(f"\n{'=' * 70}\n{t}\n{'=' * 70}")


def main():
    init_db()
    data = json.load(open(ROOT / "examples" / "client_example.json", encoding="utf-8"))
    with session_scope() as s:
        client = Client(**data, active=True, unipile_account_id="demo-account")
        s.add(client)
        s.flush()
        client_id = client.id
    engine = Engine(sleep=lambda _: None)

    title("STEP 1 - Find leads (topic posts, searches) and let the AI score them")
    print(engine.find_leads(client_id))
    with session_scope() as s:
        for lead in s.query(Lead).order_by(Lead.score.desc()):
            print(f"  {lead.score:>2}/10  {lead.status:<12} {lead.name:<14} via {lead.source_type:<14} {lead.headline}")
            if lead.intent_signal:
                print(f"         signal: {lead.intent_signal}")
            if lead.angle:
                print(f"         angle:  {lead.angle}")

    title("STEP 2 - First messages / connection requests (within daily limits)")
    print("sent:", engine.send_outreach(client_id, pace=False))
    with session_scope() as s:
        for lead in s.query(Lead).filter(Lead.status.in_(["contacted", "invited"])):
            first = lead.messages[0]
            print(f"\n  -> {lead.name} [{first.kind}]\n     {first.text}")

    title("STEP 3 - A lead replies: 'Sounds interesting, how much is it?'")
    with session_scope() as s:
        lead = s.query(Lead).filter(Lead.status == "contacted").first()
        lead_id, chat_id, provider_id = lead.id, lead.chat_id, lead.provider_id
    lid, mid = engine.handle_inbound(InboundMessage(
        account_id="demo-account", chat_id=chat_id, sender_provider_id=provider_id,
        text="Sounds interesting, how much is it?", message_id="demo-msg-1"))
    print("AI result:", engine.respond_to_lead(lid, mid, delay=False))
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        print(f"  Stage now: {lead.status}")
        print(f"  AI answer: {lead.messages[-1].text}")
        token = lead.token

    title("STEP 4 - The lead clicks the checkout link")
    print("  redirects to:", engine.record_click(token))

    title("STEP 5 - Follow-ups for people who did not reply (pretend 2 days passed)")
    with session_scope() as s:
        for lead in s.query(Lead).filter(Lead.status == "contacted"):
            lead.first_contact_at = utcnow() - timedelta(days=2)
            lead.last_outbound_at = utcnow() - timedelta(days=2)
    print(engine.run_followups(client_id))

    title("STEP 6 - Someone asks if this is a bot -> handed to the client")
    with session_scope() as s:
        lead = s.query(Lead).filter(Lead.status == "contacted").first()
        if lead:
            lid, mid = engine.handle_inbound(InboundMessage(
                account_id="demo-account", chat_id=lead.chat_id, sender_provider_id=lead.provider_id,
                text="Wait, is this an automated bot?", message_id="demo-msg-2"))
            print("AI result:", engine.respond_to_lead(lid, mid, delay=False))

    title("STEP 7 - Weekly report")
    print(json.dumps(engine.weekly_report(client_id), indent=2))
    print("\nDone. Nothing was sent anywhere (DRY_RUN). Data is in demo.db.")


if __name__ == "__main__":
    main()
