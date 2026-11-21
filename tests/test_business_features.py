"""Features promised on the sales page: 24/7 replies, Day-1 Buyer List, setup form,
Instagram + email replies through GHL, first-month guarantee."""

from datetime import timedelta

from fastapi.testclient import TestClient

from closer import api
from closer.config import get_settings
from closer.db import session_scope, utcnow
from closer.engine import Engine, InboundMessage
from closer.models import Client, Lead
from tests.conftest import FakeCRM
from tests.test_lead_finding import FakeLinkedIn

H = "secret=test-secret"


class SendingCRM(FakeCRM):
    sent: list = []

    def send_message(self, lead, text, channel, subject=""):
        SendingCRM.sent.append((channel, lead.ghl_contact_id, text))
        return "msg-1"

    def ensure_opportunity(self, lead):
        lead.ghl_opportunity_id = f"opp-{lead.id}"


def test_replies_go_out_at_night_by_default(engine, client_id, monkeypatch):
    get_settings().ignore_hours = False  # real clock rules, reply_24_7 is on by default
    engine.find_leads(client_id)
    with session_scope() as s:
        lead = s.query(Lead).filter(Lead.status == "new").first()
        lead.status, lead.chat_id, lead.is_connected = "contacted", "chat-1", True
        pid = lead.provider_id
    monkeypatch.setattr("closer.safety.local_now", lambda client, now_utc=None: utcnow().replace(hour=23))
    lid, mid = engine.handle_inbound(InboundMessage("acc-1", "chat-1", pid, "How much is it?", "n1"))
    assert engine.respond_to_lead(lid, mid, delay=False).startswith("replied")


def test_quiet_hours_when_24_7_is_off(engine, client_id, monkeypatch):
    s = get_settings()
    s.ignore_hours, s.reply_24_7 = False, False
    try:
        engine.find_leads(client_id)
        with session_scope() as db:
            lead = db.query(Lead).filter(Lead.status == "new").first()
            lead.status, lead.chat_id = "contacted", "chat-2"
            pid = lead.provider_id
        monkeypatch.setattr("closer.safety.local_now", lambda client, now_utc=None: utcnow().replace(hour=2))
        lid, mid = engine.handle_inbound(InboundMessage("acc-1", "chat-2", pid, "hi", "n2"))
        assert engine.respond_to_lead(lid, mid, delay=False) == "queued_quiet_hours"
    finally:
        s.reply_24_7 = True


def test_day1_buyer_list_builds_and_tags():
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        c = Client(name="Sara", active=True, offer="AI course", ideal_buyer="managers learning AI",
                   search_keywords="AI manager", creators="https://www.linkedin.com/in/ai-creator",
                   unipile_account_id="acc-1", buyer_list_ordered=True)
        s.add(c)
        s.flush()
        cid = c.id
    result = engine.build_buyer_list(cid, size=5)
    assert result["rounds"] >= 1 and result["qualified"] >= 1
    with session_scope() as s:
        assert s.get(Client, cid).buyer_list_done_at is not None
        assert s.query(Lead).filter(Lead.on_buyer_list.is_(True)).count() >= 1
    assert any(c[0] == "tags" and "day1-buyer-list" in c[2] for c in FakeCRM.calls)


def test_creators_are_mined_for_commenters():
    class CreatorLinkedIn(FakeLinkedIn):
        asked = []

        def creator_posts(self, account_id, creator, limit=3):
            CreatorLinkedIn.asked.append(creator)
            return [{"social_id": "urn:li:activity:99", "text": "post", "creator": "Jane"}]

    engine = Engine(linkedin=CreatorLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        c = Client(name="Sara", active=True, creators="https://linkedin.com/in/jane", search_keywords="",
                   unipile_account_id="acc-1")
        s.add(c)
        s.flush()
        cid = c.id
    engine.find_leads(cid)
    assert CreatorLinkedIn.asked == ["https://linkedin.com/in/jane"]
    with session_scope() as s:
        assert "urn:li:activity:99" in s.get(Client, cid).search_state["used_posts"]


def test_setup_form_maps_fields_and_gives_connect_link(engine):
    c = TestClient(api.app)
    api._engine = engine
    r = c.post(f"/webhooks/ghl?event=onboard&{H}", json={
        "contact_id": "dcl-contact-1", "location": {"id": "DCL-MAIN"},
        "customData": {"full_name": "Ali Raza", "email": "ali@example.com", "program_name": "AI for Marketers",
                       "program_url": "https://ali.com/course", "price": "$600",
                       "teaches": "How marketers use AI to plan campaigns",
                       "job_titles": "Marketing managers, content leads",
                       "creators_topics": "AI for marketing, https://www.linkedin.com/in/some-creator, ChatGPT tips",
                       "checkout_url": "https://ali.com/pay", "posts": "my post 1", "instagram": "@ali",
                       "buyer_list": "yes"}})
    body = r.json()
    assert body["active"] is False and body["buyer_list_ordered"] is True
    assert "/connect/" in body["connect_linkedin_url"]
    with session_scope() as s:
        cl = s.get(Client, body["client_id"])
        assert cl.ghl_location_id == ""  # DCL's own location is never used as the client's sub-account
        assert cl.creators == "https://www.linkedin.com/in/some-creator"
        assert cl.search_keywords == "AI for marketing, ChatGPT tips"
        assert "Marketing managers" in cl.ideal_buyer and "plan campaigns" in cl.offer
        assert cl.voice_samples == "my post 1" and cl.instagram_handle == "@ali"
    # Second client from the same DCL account must not overwrite the first
    r2 = c.post(f"/webhooks/ghl?event=onboard&{H}", json={"contact_id": "dcl-contact-2", "location": {"id": "DCL-MAIN"},
                                                          "customData": {"full_name": "Second Coach"}})
    assert r2.json()["client_id"] != body["client_id"]
    # Cancel by contact id
    r3 = c.post(f"/webhooks/ghl?event=cancel&{H}", json={"contact_id": "dcl-contact-1"})
    assert r3.json()["active"] is False


def test_instagram_and_email_replies_go_through_ghl(client_id):
    SendingCRM.sent = []
    engine = Engine(crm_factory=SendingCRM, sleep=lambda _: None)
    with session_scope() as s:
        s.get(Client, client_id).ghl_location_id = "loc-sara"
    api._engine = engine
    c = TestClient(api.app)
    r = c.post(f"/webhooks/ghl?event=inbound&channel=instagram&{H}", json={
        "contact_id": "ig-contact-1", "full_name": "Maya", "location": {"id": "loc-sara"},
        "customData": {"message": "Hi! How much is your course?"}})
    lead_id = r.json()["lead_id"]
    assert lead_id
    assert SendingCRM.sent and SendingCRM.sent[0][0] == "instagram"  # reply went out through GHL
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.channel == "instagram" and lead.status == "link_sent"
        assert "/go/" in lead.messages[-1].text
    c.post(f"/webhooks/ghl?event=inbound&channel=email&{H}", json={
        "contact_id": "mail-1", "location": {"id": "loc-sara"}, "customData": {"message": "Tell me more"}})
    assert SendingCRM.sent[-1][0] == "email"


def test_first_month_guarantee_flag(engine, client_id):
    with session_scope() as s:
        s.get(Client, client_id).live_since = utcnow() - timedelta(days=31)
    with session_scope() as s:
        g = engine.client_stats(s, s.get(Client, client_id))["first_month_guarantee"]
    assert g["days_live"] == 31 and g["sales_in_first_30_days"] == 0 and g["next_month_free"] is True


def test_linkedin_sync_saves_the_only_free_account(client_id, monkeypatch, capsys):
    from closer import cli
    from closer.linkedin import UnipileClient

    monkeypatch.setattr(UnipileClient, "configured", property(lambda self: True))
    accounts = [{"id": "acc_taken", "name": "Other Coach", "provider_id": "", "username": "", "created_at": "1"},
                {"id": "acc_new", "name": "Sara Ahmed", "provider_id": "", "username": "", "created_at": "2"}]
    monkeypatch.setattr(UnipileClient, "list_accounts", lambda self: accounts)
    with session_scope() as s:
        s.add(Client(name="Other", unipile_account_id="acc_taken"))
    assert cli.main(["linkedin-sync", str(client_id)]) == 0
    with session_scope() as s:
        c = s.get(Client, client_id)
        assert c.unipile_account_id == "acc_new" and c.linkedin_status == "ok"
    assert "LinkedIn connected" in capsys.readouterr().out
    # Two free accounts: it asks instead of guessing
    accounts.append({"id": "acc_third", "name": "Someone", "provider_id": "", "username": "", "created_at": "3"})
    with session_scope() as s:
        s.get(Client, client_id).unipile_account_id = ""
    assert cli.main(["linkedin-sync", str(client_id)]) == 1



def test_preview_writes_samples_without_saving_anything(client_id, tmp_path, capsys):
    from closer import cli

    out = tmp_path / "preview.md"
    assert cli.main(["preview", str(client_id), "--count", "2", "--out", str(out)]) == 0
    text = out.read_text()
    assert "Connection request note" in text and "Last follow-up" in text and "[checkout link]" in text
    with session_scope() as s:
        assert s.query(Lead).count() == 0  # nothing saved


def test_buyer_list_detected_from_contact_tag(engine):
    c = TestClient(api.app)
    api._engine = engine
    r = c.post(f"/webhooks/ghl?event=onboard&{H}", json={
        "contact_id": "dcl-tag-1", "tags": ["customer", "buyer-list"], "customData": {"full_name": "Tag Buyer"}})
    assert r.json()["buyer_list_ordered"] is True
