"""Things that keep clients happy: warm-up, quality guard, disconnect alerts, Facebook, status."""

from datetime import timedelta

from fastapi.testclient import TestClient

from closer import api, quality, safety
from closer.brain import FakeBrain
from closer.db import session_scope, utcnow
from closer.engine import Engine, InboundMessage
from closer.linkedin import AccountDisconnected
from closer.models import Alert, Client, Lead
from tests.conftest import FakeCRM
from tests.test_business_features import SendingCRM
from tests.test_lead_finding import FakeLinkedIn


# ---------------------------------------------------------------- warm-up
def test_warm_up_ramps_caps_over_four_weeks():
    c = Client(name="x")
    assert safety.invite_cap(c) == 20  # not started yet: full caps (nothing runs anyway)
    c.linkedin_connected_at = utcnow()
    assert (safety.invite_cap(c), safety.message_cap(c)) == (5, 10)
    c.linkedin_connected_at = utcnow() - timedelta(days=14)
    assert (safety.invite_cap(c), safety.message_cap(c)) == (12, 30)
    c.linkedin_connected_at = utcnow() - timedelta(days=40)
    assert (safety.invite_cap(c), safety.message_cap(c)) == (20, 50)


# ---------------------------------------------------------------- quality guard
def test_quality_check_catches_embarrassing_messages():
    ok = quality.check_message("Hi Ali, saw your post about AI. What's hardest for you?", lead_name="Ali Khan")
    assert ok == []
    assert quality.check_message("Hi [Name], great post!", lead_name="Ali")
    assert any("greets" in p for p in quality.check_message("Hi Sarah, hello!", lead_name="Ali Khan"))
    assert any("link" in p for p in quality.check_message("See https://evil.example.com", lead_name="Ali"))
    assert any("as an ai" in p for p in quality.check_message("As an AI I think...", lead_name="Ali"))
    assert any("limit" in p for p in quality.check_message("x" * 301, kind="invite"))
    assert any("repeats" in p for p in quality.check_message("Same text", previous=["same text"]))
    assert quality.check_message("Details: https://closer.test/go/abc", allowed_link="https://closer.test/go/abc") == []


class BadThenGoodBrain(FakeBrain):
    def __init__(self, bad_times):
        self.bad_times = bad_times
        self.feedback_seen = []

    def write_opener(self, client, lead, as_invite_note, feedback=""):
        self.feedback_seen.append(feedback)
        if self.bad_times > 0:
            self.bad_times -= 1
            return "Hi [First Name], quick question for you!"
        return super().write_opener(client, lead, as_invite_note)


def _client_with_leads(engine):
    with session_scope() as s:
        c = Client(name="Sara", active=True, offer="AI course", ideal_buyer="managers learning AI",
                   search_keywords="AI manager", unipile_account_id="acc-1")
        s.add(c)
        s.flush()
        cid = c.id
    engine.find_leads(cid)
    return cid


def test_bad_draft_is_rewritten_with_feedback():
    brain = BadThenGoodBrain(bad_times=1)
    engine = Engine(brain=brain, linkedin=FakeLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    cid = _client_with_leads(engine)
    assert engine.send_outreach(cid, max_sends=1, pace=False) == 1
    assert "placeholder" in brain.feedback_seen[1]  # second attempt was told what was wrong


def test_draft_that_stays_bad_is_never_sent():
    engine = Engine(brain=BadThenGoodBrain(bad_times=99), linkedin=FakeLinkedIn(), crm_factory=FakeCRM,
                    sleep=lambda _: None)
    cid = _client_with_leads(engine)
    assert engine.send_outreach(cid, max_sends=1, pace=False) == 0
    with session_scope() as s:
        held = s.query(Lead).filter(Lead.needs_human.is_(True)).all()
        assert held and all(m.direction != "out" for lead in held for m in lead.messages)
    assert any(c[0] == "note" and "held back" in c[2] for c in FakeCRM.calls)


# ---------------------------------------------------------------- LinkedIn disconnected
class DisconnectingLinkedIn(FakeLinkedIn):
    def search_posts(self, account_id, keywords, limit=10):
        raise AccountDisconnected("Unipile -> 401: account disconnected, credentials required")


def test_disconnect_pauses_linkedin_and_alerts_once():
    engine = Engine(linkedin=DisconnectingLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        c = Client(name="Sara", active=True, search_keywords="AI", unipile_account_id="acc-1", email="s@x.com")
        s.add(c)
        s.flush()
        cid = c.id
    engine.find_leads(cid)
    with session_scope() as s:
        c = s.get(Client, cid)
        assert c.linkedin_status == "disconnected" and "LinkedIn disconnected" in c.last_error
        assert s.query(Alert).filter(Alert.key == f"linkedin-disconnected:{cid}").count() == 1
    assert engine.find_leads(cid)["skipped"] == "LinkedIn not connected"
    assert engine.send_outreach(cid, pace=False) == 0


def test_account_status_webhook_reconnects(engine, client_id):
    with session_scope() as s:
        s.get(Client, client_id).linkedin_status = "disconnected"
    api._engine = engine
    c = TestClient(api.app)
    r = c.post("/webhooks/unipile?secret=test-secret",
               json={"type": "account.status.running", "account_id": "acc-1", "payload": {}})
    assert r.json()["received"] == "account.status.running"
    with session_scope() as s:
        cl = s.get(Client, client_id)
        assert cl.linkedin_status == "ok" and cl.linkedin_connected_at is not None


def test_reply_waits_while_disconnected(engine, client_id):
    engine.find_leads(client_id)
    with session_scope() as s:
        lead = s.query(Lead).filter(Lead.status == "new").first()
        lead.status, lead.chat_id = "contacted", "chat-9"
        pid = lead.provider_id
    lid, mid = engine.handle_inbound(InboundMessage("acc-1", "chat-9", pid, "hi", "w1"))
    with session_scope() as s:
        s.get(Client, client_id).linkedin_status = "disconnected"
    assert engine.respond_to_lead(lid, mid, delay=False) == "queued_disconnected"


def test_job_errors_are_recorded(engine, client_id):
    engine.record_error(client_id, "find_leads", RuntimeError("boom"))
    with session_scope() as s:
        assert "boom" in s.get(Client, client_id).last_error


# ---------------------------------------------------------------- Facebook Messenger
def test_facebook_messenger_reply_and_24h_window(client_id):
    SendingCRM.sent = []
    engine = Engine(crm_factory=SendingCRM, sleep=lambda _: None)
    with session_scope() as s:
        s.get(Client, client_id).ghl_location_id = "loc-fb"
    lid, mid = engine.handle_ghl_inbound("loc-fb", "fb-1", "How much is the course?", "facebook", "Omar")
    assert engine.respond_to_lead(lid, mid, delay=False).startswith("replied")
    assert SendingCRM.sent[-1][0] == "facebook"
    # A reply that would go out more than 24h after their message is handed to the client instead
    lid2, mid2 = engine.handle_ghl_inbound("loc-fb", "fb-2", "hello?", "facebook", "Lina")
    with session_scope() as s:
        s.get(Lead, lid2).last_inbound_at = utcnow() - timedelta(hours=30)
    assert engine.respond_to_lead(lid2, mid2, delay=False) == "escalated_window"


# ---------------------------------------------------------------- status
def test_status_command_runs(client_id, capsys):
    from closer import cli

    assert cli.main(["status"]) == 0
    out = capsys.readouterr().out
    assert "Sara Ahmed" in out and "LinkedIn:" in out and "Today:" in out



def test_whatsapp_alert_via_callmebot(monkeypatch):
    import httpx
    from closer import alerts
    from closer.config import get_settings
    sent = []
    monkeypatch.setattr(httpx, "get", lambda url, timeout=30, params=None: sent.append((url, params)) or
                        httpx.Response(200, text="Message queued", request=httpx.Request("GET", url)))
    assert alerts.send_whatsapp("hi") is False and sent == []  # not configured -> nothing sent
    s = get_settings()
    monkeypatch.setattr(s, "whatsapp_alert_phone", "+40712345678")
    monkeypatch.setattr(s, "callmebot_api_key", "123456")
    assert alerts.notify("yes-1", "YES from Maya", "close now", every_hours=0)
    assert sent[0][0] == "https://api.callmebot.com/whatsapp.php"
    assert sent[0][1] == {"phone": "+40712345678", "text": "*YES from Maya*\nclose now", "apikey": "123456"}


def test_outreach_hours_sends_the_daily_quota_faster(client_id, monkeypatch):
    from closer import jobs
    from closer.config import get_settings
    from closer.db import session_scope
    from closer.models import Client
    with session_scope() as s:
        c = s.get(Client, client_id)
        c.daily_invite_cap, c.daily_message_cap = 25, 50
    calls = []

    class E:
        def active_client_ids(self):
            return [client_id]

        def send_outreach(self, cid, max_sends=None):
            calls.append(max_sends)

    monkeypatch.setattr(get_settings(), "outreach_hours", 2)
    jobs.scheduled_outreach(E())
    assert calls == [10]  # (25 + 50) / (2 h * 4 runs) -> the 25 invites go out within about 2 hours
    monkeypatch.setattr(get_settings(), "outreach_hours", 0)
    jobs.scheduled_outreach(E())
    assert calls[-1] == 2  # spread over the 11-hour working day


def test_cli_explains_an_unreachable_database(monkeypatch, capsys):
    from sqlalchemy.exc import OperationalError
    from closer import cli

    def boom():
        raise OperationalError("connect", {}, Exception("connection to server failed: Operation timed out"))

    monkeypatch.setattr(cli, "init_db", boom)
    assert cli.main(["status"]) == 1
    out = capsys.readouterr().out
    assert "Can't reach the database" in out and "internet connection" in out and "Traceback" not in out


def test_linkedin_status_recovers_without_webhook(client_id, capsys):
    from closer import cli
    from closer.db import session_scope
    from closer.engine import Engine
    from closer.models import Client
    from tests.conftest import FakeCRM
    from tests.test_lead_finding import FakeLinkedIn

    class StatusLI(FakeLinkedIn):
        status = "disconnected"

        def account_status(self, account_id):
            return StatusLI.status

    engine = Engine(linkedin=StatusLI(), crm_factory=FakeCRM, sleep=lambda _: None)
    assert engine.refresh_linkedin_status(client_id) == "disconnected"
    with session_scope() as s:
        assert s.get(Client, client_id).linkedin_status == "disconnected"
    StatusLI.status = "running"
    assert engine.refresh_linkedin_status(client_id) == "running"
    with session_scope() as s:
        c = s.get(Client, client_id)
        assert c.linkedin_status == "ok" and not c.last_error.startswith("LinkedIn disconnected")


def test_resend_refusal_reason_is_logged(monkeypatch, caplog):
    import httpx
    from closer import alerts
    from closer.config import get_settings
    monkeypatch.setattr(get_settings(), "resend_api_key", "re_x")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: httpx.Response(
        403, json={"message": "You can only send testing emails to your own email address (me@x.com)."},
        request=httpx.Request("POST", "https://api.resend.com/emails")))
    assert alerts.send_email(["alin@example.com"], "s", "t") is False
    assert "only send testing emails to your own email address" in caplog.text
