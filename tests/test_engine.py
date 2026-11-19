from datetime import timedelta

from closer.db import session_scope, utcnow
from closer.engine import InboundMessage
from closer.models import Lead, Message
from tests.conftest import FakeCRM


def _contacted_lead(engine, client_id):
    engine.find_leads(client_id)
    engine.send_outreach(client_id, pace=False)
    with session_scope() as s:
        lead = s.query(Lead).filter(Lead.status == "contacted").first()
        return lead.id, lead.chat_id, lead.provider_id


def test_find_leads_scores_and_dedupes(engine, client_id):
    first = engine.find_leads(client_id)
    assert first["qualified"] >= 1
    again = engine.find_leads(client_id)
    assert again["new"] == 0  # same people are never added twice
    with session_scope() as s:
        statuses = {lead.status for lead in s.query(Lead)}
    assert statuses <= {"new", "disqualified"}
    assert any(c[0] == "contact" for c in FakeCRM.calls)


def test_outreach_connected_get_chat_others_get_invite(engine, client_id):
    engine.find_leads(client_id)
    sent = engine.send_outreach(client_id, pace=False)
    assert sent >= 2
    with session_scope() as s:
        for lead in s.query(Lead).filter(Lead.status.in_(["contacted", "invited"])):
            kinds = [m.kind for m in lead.messages]
            assert kinds == (["opener"] if lead.is_connected else ["invite"])
            if lead.status == "contacted":
                assert lead.chat_id


def test_daily_caps_are_respected(engine, client_id):
    with session_scope() as s:
        from closer.models import Client
        c = s.get(Client, client_id)
        c.daily_message_cap = 1
        c.daily_invite_cap = 1
    engine.find_leads(client_id)
    assert engine.send_outreach(client_id, pace=False) == 2  # 1 chat + 1 invite
    assert engine.send_outreach(client_id, pace=False) == 0


def test_reply_with_price_question_sends_tracking_link(engine, client_id):
    lead_id, chat_id, provider_id = _contacted_lead(engine, client_id)
    lid, mid = engine.handle_inbound(InboundMessage("acc-1", chat_id, provider_id, "How much is it?", "m1"))
    assert lid == lead_id
    assert engine.respond_to_lead(lid, mid, delay=False) == "replied:interested"
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.status == "link_sent"
        assert f"https://closer.test/go/{lead.token}" in lead.messages[-1].text
        token = lead.token
    assert engine.record_click(token) == "https://pay.example.com/ai"
    with session_scope() as s:
        assert s.get(Lead, lead_id).link_clicks == 1


def test_duplicate_webhook_ignored(engine, client_id):
    _, chat_id, provider_id = _contacted_lead(engine, client_id)
    assert engine.handle_inbound(InboundMessage("acc-1", chat_id, provider_id, "hi", "dup-1"))[0]
    assert engine.handle_inbound(InboundMessage("acc-1", chat_id, provider_id, "hi", "dup-1")) == (None, None)


def test_stop_message_closes_lead_without_reply(engine, client_id):
    lead_id, chat_id, provider_id = _contacted_lead(engine, client_id)
    assert engine.handle_inbound(InboundMessage("acc-1", chat_id, provider_id, "Please stop messaging me", "m2")) == (None, None)
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.status == "opted_out"
        assert [m.kind for m in lead.messages][-1] == "inbound"


def test_asked_if_ai_is_handed_to_human(engine, client_id):
    lead_id, chat_id, provider_id = _contacted_lead(engine, client_id)
    lid, mid = engine.handle_inbound(InboundMessage("acc-1", chat_id, provider_id, "Is this a bot?", "m3"))
    assert engine.respond_to_lead(lid, mid, delay=False) == "escalated"
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.needs_human and not lead.needs_reply
        assert lead.messages[-1].direction == "in"  # nothing sent automatically


def test_unknown_sender_is_ignored(engine, client_id):
    assert engine.handle_inbound(InboundMessage("acc-1", "other-chat", "stranger", "hello", "m4")) == (None, None)


def test_client_manual_message_pauses_ai(engine, client_id):
    lead_id, chat_id, _ = _contacted_lead(engine, client_id)
    engine.handle_inbound(InboundMessage("acc-1", chat_id, "sara-self", "Hey, Sara here personally!", "m5"))
    with session_scope() as s:
        assert s.get(Lead, lead_id).paused


def test_newer_message_supersedes_older_reply_task(engine, client_id):
    _, chat_id, provider_id = _contacted_lead(engine, client_id)
    lid, first = engine.handle_inbound(InboundMessage("acc-1", chat_id, provider_id, "hi", "a"))
    _, second = engine.handle_inbound(InboundMessage("acc-1", chat_id, provider_id, "how much?", "b"))
    assert engine.respond_to_lead(lid, first, delay=False) == "superseded"
    assert engine.respond_to_lead(lid, second, delay=False).startswith("replied")


def test_quiet_hours_queue_reply(engine, client_id, monkeypatch):
    _, chat_id, provider_id = _contacted_lead(engine, client_id)
    lid, mid = engine.handle_inbound(InboundMessage("acc-1", chat_id, provider_id, "hi", "q1"))
    monkeypatch.setattr("closer.safety.in_quiet_hours", lambda client, now_utc=None: True)
    assert engine.respond_to_lead(lid, mid, delay=False) == "queued_quiet_hours"
    monkeypatch.setattr("closer.safety.in_quiet_hours", lambda client, now_utc=None: False)
    assert engine.process_pending_replies() == 1


def test_followup_sequence_and_last_message_has_link(engine, client_id):
    lead_id, _, _ = _contacted_lead(engine, client_id)
    for day in (2, 4, 7, 10, 14):
        with session_scope() as s:
            lead = s.get(Lead, lead_id)
            lead.first_contact_at = utcnow() - timedelta(days=day)
            lead.last_outbound_at = utcnow() - timedelta(days=1, minutes=5)
        engine.run_followups(client_id)
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        followups = [m for m in lead.messages if m.kind == "followup"]
        assert len(followups) == 5
        assert "https://closer.test/go/" in followups[-1].text
        assert lead.status == "link_sent"


def test_unanswered_sequence_closes_lead(engine, client_id):
    lead_id, _, _ = _contacted_lead(engine, client_id)
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        lead.followup_step = 5
        lead.first_contact_at = utcnow() - timedelta(days=18)
    engine.run_followups(client_id)
    with session_scope() as s:
        assert s.get(Lead, lead_id).status == "lost"


def test_accepted_invite_with_note_becomes_contacted(engine, client_id):
    engine.find_leads(client_id)
    engine.send_outreach(client_id, pace=False)
    with session_scope() as s:
        lead = s.query(Lead).filter(Lead.status == "invited").first()
        pid, lead_id = lead.provider_id, lead.id
    assert engine.handle_accepted("acc-1", pid)
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.status == "contacted" and lead.is_connected


def test_weekly_report(engine, client_id):
    _contacted_lead(engine, client_id)
    stats = engine.weekly_report(client_id)
    assert stats["messages_sent"] >= 1
    with session_scope() as s:
        assert s.query(Message).count() >= 1
