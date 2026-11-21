from fastapi.testclient import TestClient

from closer import api
from closer.db import session_scope
from closer.models import Lead
from tests.conftest import FakeCRM

H = {"X-Webhook-Secret": "test-secret"}
ADMIN = {"X-Admin-Key": "test-admin"}


def make_client(engine):
    api._engine = engine
    return TestClient(api.app)


def test_health_and_auth(engine):
    c = make_client(engine)
    assert c.get("/health").json()["dry_run"] is True
    assert c.post("/webhooks/unipile", json={}).status_code == 401
    assert c.get("/admin/clients").status_code == 401


def test_admin_create_and_list_client(engine):
    c = make_client(engine)
    r = c.post("/admin/clients", headers=ADMIN, json={"name": "Test Coach", "search_keywords": "coach"})
    assert r.status_code == 200 and r.json()["name"] == "Test Coach"
    assert len(c.get("/admin/clients", headers=ADMIN).json()) == 1


def test_unipile_message_webhook_triggers_reply(engine, client_id):
    engine.find_leads(client_id)
    engine.send_outreach(client_id, pace=False)
    with session_scope() as s:
        lead = s.query(Lead).filter(Lead.status == "contacted").first()
        payload = {"type": "message.new", "account_id": "acc-1",
                   "payload": {"object": "Message", "id": "wh-1", "chat_id": lead.chat_id,
                               "sender_id": lead.provider_id, "text": "What does it cost?",
                               "is_sender": False, "is_event": False}}
        lead_id = lead.id
    c = make_client(engine)
    r = c.post("/webhooks/unipile", headers=H, json=payload)
    assert r.json()["received"] == "message.new"
    with session_scope() as s:  # background task already ran (TestClient runs it before returning)
        assert s.get(Lead, lead_id).status == "link_sent"


def test_ghl_pause_and_won_events(engine, client_id):
    engine.find_leads(client_id)
    with session_scope() as s:
        from closer.models import Client
        s.get(Client, client_id).ghl_location_id = "loc-1"
        lead = s.query(Lead).filter(Lead.status == "new").first()
        contact_id, lead_id = lead.ghl_contact_id, lead.id
    c = make_client(engine)
    body = {"contact_id": contact_id, "location": {"id": "loc-1"}}
    assert c.post("/webhooks/ghl?event=pause&secret=test-secret", json=body).status_code == 200
    assert c.post("/webhooks/ghl?event=won&secret=test-secret", json=body).status_code == 200
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.paused and lead.status == "won"
    assert FakeCRM.calls


def test_ghl_onboarding_creates_inactive_client(engine):
    c = make_client(engine)
    r = c.post("/webhooks/ghl?event=onboard&secret=test-secret", json={
        "full_name": "New Coach", "location": {"id": "loc-9"},
        "customData": {"offer": "Coaching", "checkout_url": "https://pay/x", "search_keywords": "founder"}})
    assert r.json()["active"] is False


def test_tracking_redirect(engine, client_id):
    engine.find_leads(client_id)
    with session_scope() as s:
        token = s.query(Lead).first().token
    c = make_client(engine)
    r = c.get(f"/go/{token}", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == "https://pay.example.com/ai"
    assert c.get("/go/nope", follow_redirects=False).status_code == 404
