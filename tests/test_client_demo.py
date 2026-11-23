"""Showing the client real output: live test leads and the client report."""

from closer import cli
from closer.config import get_settings
from closer.db import session_scope
from closer.engine import Engine
from closer.linkedin import UnipileClient
from closer.models import Lead
from tests.conftest import FakeCRM
from tests.test_lead_finding import FakeLinkedIn


def test_test_lead_gets_a_real_send_even_in_dry_run(client_id):
    assert get_settings().dry_run is True
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        lead = Lead(client_id=client_id, provider_id="ACoFriend", name="Friend Test", headline="Ops manager",
                    status="new", is_test=True, is_connected=False, score=10)
        s.add(lead)
        s.flush()
        lead_id = lead.id
    result = engine.contact_test_lead(lead_id)
    assert result.startswith("sent (connection request")
    assert li.sent[-1][0] == "invite" and li.sent[-1][1] == "ACoFriend"
    with session_scope() as s:
        assert s.get(Lead, lead_id).status == "invited"
    assert engine.contact_test_lead(lead_id) == "already invited"


def test_normal_leads_still_blocked_in_dry_run(client_id):
    import httpx
    calls = []
    real = httpx.request
    httpx.request = lambda *a, **k: calls.append(a) or real(*a, **k)
    try:
        UnipileClient(dsn="https://api.unipile.com/v2", api_key="k").send_invite("acc", "x", "hi")
    finally:
        httpx.request = real
    assert calls == []  # DRY_RUN: nothing sent without force


def test_add_test_lead_command(client_id, monkeypatch, capsys):
    monkeypatch.setattr(UnipileClient, "get_profile", lambda self, acc, ident: {
        "id": "ACoFriend2", "public_identifier": ident, "name": "Sam Friend", "headline": "Team lead",
        "profile_url": f"https://www.linkedin.com/in/{ident}", "location": "Lahore", "about": "", "is_connected": True})
    assert cli.main(["add-test-lead", str(client_id), "https://www.linkedin.com/in/sam-friend/"]) == 0
    with session_scope() as s:
        lead = s.query(Lead).filter(Lead.provider_id == "ACoFriend2").one()
        assert lead.is_test and lead.status == "new" and lead.public_identifier == "sam-friend"
    assert "test-send" in capsys.readouterr().out


def test_client_report(engine, client_id, tmp_path):
    engine.find_leads(client_id)
    out = tmp_path / "report.html"
    assert cli.main(["client-report", str(client_id), "--out", str(out), "--messages", "2"]) == 0
    page = out.read_text()
    assert "what your AI Closer is doing" in page and "Who the AI found for you" in page
    assert "Connection request note" in page and "Test mode" in page
    assert "<script" not in page.lower()


def test_invitation_note_refused_is_sent_without_note(client_id):
    from closer.linkedin import LinkedInError

    class NoteRefusingLinkedIn(FakeLinkedIn):
        def send_invite(self, account_id, provider_id, note="", force=False):
            if note:
                raise LinkedInError('Unipile -> 400: "You have reached the maximum number of characters for the custom message."')
            return super().send_invite(account_id, provider_id, note, force)

    li = NoteRefusingLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        lead = Lead(client_id=client_id, provider_id="ACoX", name="Max Test", status="new", is_test=True, score=10)
        s.add(lead)
        s.flush()
        lead_id = lead.id
    assert "without a note" in engine.contact_test_lead(lead_id)
    assert li.sent[-1] == ("invite", "ACoX", "")
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.status == "invited" and lead.first_contact_at is None  # opener goes out after acceptance


def test_invite_notes_respect_linkedins_200_characters():
    from closer import quality
    assert quality.check_message("x" * 201, kind="invite")
    assert quality.check_message("Hi Ali, " + "x" * 150, kind="invite", lead_name="Ali") == []


def test_test_send_again_after_accepting_sends_the_opener(client_id):
    from closer.linkedin import LinkedInError

    class NoteRefusingLinkedIn(FakeLinkedIn):
        accepted = False

        def send_invite(self, account_id, provider_id, note="", force=False):
            if note:
                raise LinkedInError("maximum number of characters for the custom message")
            return super().send_invite(account_id, provider_id, note, force)

        def start_chat(self, account_id, provider_id, text, force=False):
            if not self.accepted:
                raise LinkedInError("Unipile -> 422: recipient is not a connection")
            return super().start_chat(account_id, provider_id, text, force)

    li = NoteRefusingLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        lead = Lead(client_id=client_id, provider_id="ACoY", name="Max Test", status="new", is_test=True, score=10)
        s.add(lead)
        s.flush()
        lead_id = lead.id
    assert "without a note" in engine.contact_test_lead(lead_id)
    assert engine.contact_test_lead(lead_id).startswith("not sent")
    li.accepted = True
    assert engine.contact_test_lead(lead_id).startswith("sent (message)")
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.status == "contacted" and lead.is_connected and lead.first_contact_at and lead.chat_id
    assert engine.contact_test_lead(lead_id) == "already contacted"


def test_check_test_replies_answers_without_webhook(client_id):
    class ChatLinkedIn(FakeLinkedIn):
        inbox = []

        def chat_messages(self, account_id, chat_id, limit=20):
            return list(reversed(self.inbox))  # newest first, like Unipile

    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        lead = Lead(client_id=client_id, provider_id="ACoZ", name="Max Test", status="new", is_test=True,
                    score=10, is_connected=True)
        s.add(lead)
        s.flush()
        lead_id = lead.id
    assert engine.contact_test_lead(lead_id).startswith("sent (message)")
    assert engine.check_test_replies(lead_id) == []  # nothing from them yet
    li.inbox = [{"id": "m1", "text": "Sounds interesting, what does it cost?", "sender_id": "ACoZ",
                 "is_sender": False, "is_event": False, "timestamp": ""}]
    lines = engine.check_test_replies(lead_id)
    assert lines[0] == "They wrote: Sounds interesting, what does it cost?"
    assert lines[1].startswith("AI answered")
    assert engine.check_test_replies(lead_id) == []  # already answered, not twice
    with session_scope() as s:
        kinds = [m.kind for m in s.get(Lead, lead_id).messages]
        assert kinds.count("inbound") == 1 and kinds.count("reply") == 1


def test_reset_test_lead_deletes_ai_messages_and_starts_again(client_id):
    class ChatLinkedIn(FakeLinkedIn):
        inbox, deleted = [], []

        def chat_messages(self, account_id, chat_id, limit=20):
            return list(reversed(self.inbox))

        def delete_message(self, account_id, chat_id, message_id, force=False):
            self.deleted.append(message_id)

    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        lead = Lead(client_id=client_id, provider_id="ACoR", name="Max Test", status="new", is_test=True,
                    score=10, is_connected=True)
        s.add(lead)
        s.flush()
        lead_id = lead.id
    opener = engine.contact_test_lead(lead_id).split(": ", 1)[1]
    li.inbox = [{"id": "a1", "text": opener, "sender_id": "me", "is_sender": True, "is_event": False,
                 "timestamp": "2020-01-01T10:00:00.000Z"},
                {"id": "m1", "text": "What does it cost?", "sender_id": "ACoR", "is_sender": False,
                 "is_event": False, "timestamp": "2020-01-01T10:01:00.000Z"}]
    engine.check_test_replies(lead_id)  # old timestamp but first test: since is set now -> ignored
    lines = engine.reset_test_lead(lead_id)
    assert li.deleted == ["a1"] and "deleted 1" in lines[0]
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.status == "new" and not lead.messages and lead.first_contact_at is None and lead.chat_id
    assert engine.contact_test_lead(lead_id).startswith("sent (message)")
    assert engine.check_test_replies(lead_id) == []  # the old reply from before the reset is not answered


def test_quality_guard_blocks_scripted_and_repeated_phrases():
    from closer import quality
    assert quality.check_message("Quick check so I don't waste your time: what do you sell?")
    earlier = ["Thanks Muhammad. What are you selling at Hivenox, and who's the buyer?"]
    assert quality.check_message("Got it. What are you selling at Hivenox, and who's the buyer?", previous=earlier)
    assert quality.check_message("Makes sense. Who usually buys from you?", previous=earlier) == []
