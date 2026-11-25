"""The Unipile v2 connector sends exactly the requests documented in docs/unipile/ (no network)."""

import hashlib
import hmac
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from closer import api
from closer.config import get_settings
from closer.db import session_scope
from closer.engine import Engine, InboundMessage
from closer.linkedin import AccountDisconnected, UnipileClient, native_post_id
from closer.models import Client, Lead
from tests.conftest import FakeCRM

ACC = "acc_01test"


class FakeHTTP:
    """Records httpx.request calls and answers from a route table."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, method, url, headers=None, timeout=None, params=None, json=None, **kw):
        path = url.split("/v2", 1)[1]
        self.calls.append({"method": method, "path": path, "params": params or {}, "json": json,
                           "headers": headers})
        status, body = self.routes.get((method, path), (200, {}))
        return httpx.Response(status, json=body, request=httpx.Request(method, url))


@pytest.fixture
def li(monkeypatch):
    def make(routes, dry_run=True):
        fake = FakeHTTP(routes)
        monkeypatch.setattr(httpx, "request", fake)
        get_settings().dry_run = dry_run
        client = UnipileClient(dsn="https://api.unipile.com/v2/", api_key="key")
        return client, fake
    yield make
    get_settings().dry_run = True


def test_base_url_forms():
    assert UnipileClient(dsn="https://api.unipile.com/v2/", api_key="k").base == "https://api.unipile.com/v2"
    assert UnipileClient(dsn="api8.unipile.com:13851", api_key="k").base == "https://api8.unipile.com:13851/v2"
    assert UnipileClient(dsn="", api_key="k").base == "https://api.unipile.com/v2"
    assert native_post_id("https://www.linkedin.com/posts/jane_ai-activity-7461257878499151234-AbCd") \
        == "activity:7461257878499151234"


def test_people_search_and_pagination(li):
    client, fake = li({("POST", f"/{ACC}/linkedin/search/people"): (200, {
        "data": [{"object": "PeopleSearchResult", "id": "ACoAA1", "display_name": "Ali Khan",
                  "public_identifier": "ali-khan", "profile_url": "https://www.linkedin.com/in/ali-khan",
                  "headline": "HR Manager", "location": "Lahore", "network_distance": "SECOND_DEGREE",
                  "product": "classic"}],
        "next_cursor": "c2"})})
    people, cursor = client.search_people(ACC, "AI manager", limit=10, cursor="c1")
    call = fake.calls[0]
    assert call["json"] == {"keywords": "AI manager"} and call["params"] == {"cursor": "c1"}
    assert cursor == "c2"
    assert people[0]["id"] == "ACoAA1" and people[0]["name"] == "Ali Khan" and people[0]["headline"] == "HR Manager"
    assert people[0]["is_connected"] is False


def test_saved_search_urls(li):
    client, fake = li({})
    client.search_people(ACC, search_url="https://www.linkedin.com/search/results/people/?keywords=ai")
    client.search_people(ACC, search_url="https://www.linkedin.com/sales/search/people?query=x")
    assert fake.calls[0]["path"] == f"/{ACC}/linkedin/search"
    assert fake.calls[1]["path"] == f"/{ACC}/linkedin/sales-navigator/search"
    assert fake.calls[0]["json"]["url"].startswith("https://www.linkedin.com/search")


def test_posts_comments_reactions(li):
    client, fake = li({
        ("POST", f"/{ACC}/linkedin/search/posts"): (200, {"data": [
            {"id": "post64", "text": "How do I start with AI?", "share_url": "u",
             "author": {"id": "ACoAuthor", "type": "individual", "display_name": "Sam", "description": "PM"}},
            {"id": "post65", "text": "Company news", "author": {"id": "co1", "type": "organization",
                                                                "display_name": "Acme"}}]}),
        ("GET", f"/{ACC}/posts/post64/comments"): (200, {"data": [
            {"text": "I need this!", "is_sender": False, "author": {"id": "ACoC1", "type": "individual",
                                                                   "display_name": "Cara", "description": "Ops lead"}},
            {"text": "my own comment", "is_sender": True, "author": {"id": "me", "display_name": "Me"}}]}),
        ("GET", f"/{ACC}/posts/post64/reactions"): (200, {"data": [
            {"value": "like", "is_sender": False, "sender": {"id": "ACoR1", "type": "individual", "display_name": "Ravi"}}]}),
    })
    posts = client.search_posts(ACC, "AI", limit=5)
    assert fake.calls[0]["json"] == {"keywords": "AI", "sort_by": "DATE", "date_posted": "PAST_WEEK"}
    assert fake.calls[0]["params"] == {"limit": 5}
    assert posts[0]["social_id"] == "post64" and posts[0]["author"]["headline"] == "PM"
    assert posts[1]["author"] is None  # company pages are not leads
    comments = client.post_comments(ACC, "post64", "label")
    assert [c["id"] for c in comments] == ["ACoC1"] and comments[0]["signal"] == "Commented: I need this!"
    assert [r["id"] for r in client.post_reactions(ACC, "post64", "label")] == ["ACoR1"]


def test_profile_uses_v2_fields(li):
    client, _ = li({("GET", f"/{ACC}/users/ali-khan"): (200, {
        "id": "ACoAA1", "type": "individual", "display_name": "Ali Khan", "description": "HR Manager",
        "bio": "I lead a team of 12", "location": "Lahore", "specifics": {"network_distance": "FIRST_DEGREE"}})})
    p = client.get_profile(ACC, "ali-khan")
    assert p["headline"] == "HR Manager" and p["about"] == "I lead a team of 12" and p["is_connected"] is True


def test_sending_requests(li):
    client, fake = li({("POST", f"/{ACC}/inboxes/CLASSIC_PRIMARY/chats/send"): (200, {"object": "ChatStarted", "chat_id": "chat9",
                                                               "message_id": "m1"})}, dry_run=False)
    client.send_invite(ACC, "ACoAA1", "Hi Ali, saw your post")
    chat_id = client.start_chat(ACC, "ACoAA1", "Hello!")
    client.send_message(ACC, "chat9", "Follow-up")
    assert fake.calls[0]["path"] == f"/{ACC}/users/me/relation-requests"
    assert fake.calls[0]["json"] == {"user_id": "ACoAA1", "message": "Hi Ali, saw your post"}
    assert fake.calls[1]["json"] == {"users_ids": "ACoAA1", "text": "Hello!"} and chat_id == "chat9"
    assert fake.calls[2]["path"] == f"/{ACC}/chats/chat9/messages/send" and fake.calls[2]["json"] == {"text": "Follow-up"}


def test_dry_run_sends_nothing(li):
    client, fake = li({}, dry_run=True)
    client.send_invite(ACC, "x", "note")
    client.start_chat(ACC, "x", "hi")
    client.send_message(ACC, "c", "hi")
    assert fake.calls == []


def test_auth_link_and_webhook_registration(li):
    client, fake = li({("POST", "/auth/link"): (200, {"object": "HostedAuthLink", "link": "https://auth.unipile.com/x"}),
                       ("POST", "/webhooks/endpoints/"): (200, {"id": "wh1", "secret": "s3cret",
                                                                 "trigger_events": ["message.new"]})})
    assert client.hosted_auth_link("tok", "https://app/linkedin-connected", "2027-01-01T00:00:00.000Z") \
        == "https://auth.unipile.com/x"
    assert fake.calls[0]["json"] == {"providers": "linkedin", "expires_on": "2027-01-01T00:00:00.000Z",
                                     "redirect_uri": "https://app/linkedin-connected", "state": "tok"}
    created = client.create_webhook("https://app/webhooks/unipile?secret=x")
    body = fake.calls[1]["json"]
    assert created["secret"] == "s3cret" and "message.new" in body["trigger_events"] and "relation.new" in body["trigger_events"]


def test_disconnected_account_error(li):
    client, _ = li({("POST", f"/{ACC}/linkedin/search/people"): (401, {"detail": "Account disconnected, reconnect"})})
    with pytest.raises(AccountDisconnected):
        client.search_people(ACC, "x")


# ---------------------------------------------------------------- v2 webhook events
@pytest.fixture
def setup_lead(engine):
    with session_scope() as s:
        c = Client(name="Sara", active=True, unipile_account_id=ACC, public_token="tok123")
        s.add(c)
        s.flush()
        lead = Lead(client_id=c.id, provider_id="ACoLead", name="Ali", status="invited",
                    first_contact_at=__import__("closer.db", fromlist=["utcnow"]).utcnow())
        s.add(lead)
        s.flush()
        return c.id, lead.id


class ChatLookupLinkedIn:
    def chat_partner(self, account_id, chat_id):
        return "ACoLead"


def test_accepted_invite_detected_from_new_chat(setup_lead):
    _, lead_id = setup_lead
    engine = Engine(linkedin=ChatLookupLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    engine.handle_inbound(InboundMessage(ACC, "chatNEW", "ACoMe", "Hi Ali, saw your post", "m-inv", from_self=True))
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.status == "contacted" and lead.chat_id == "chatNEW" and lead.is_connected and not lead.paused


def test_relation_new_event_and_signature(setup_lead, engine, monkeypatch):
    _, lead_id = setup_lead
    api._engine = engine
    c = TestClient(api.app)
    get_settings().unipile_webhook_secret = "whsec"
    try:
        body = json.dumps({"type": "relation.new", "account_id": ACC, "payload": {"id": "ACoLead"}}).encode()
        sig = hmac.new(b"whsec", b"1700000000." + body, hashlib.sha256).hexdigest()
        bad = c.post("/webhooks/unipile?secret=test-secret", content=body,
                     headers={"unipile-signature": "t=1700000000,v0=deadbeef"})
        assert bad.status_code == 401
        ok = c.post("/webhooks/unipile?secret=test-secret", content=body,
                    headers={"unipile-signature": f"t=1700000000,v0={sig}", "content-type": "application/json"})
        assert ok.json()["received"] == "relation.new"
    finally:
        get_settings().unipile_webhook_secret = ""
    with session_scope() as s:
        assert s.get(Lead, lead_id).is_connected


def test_connect_callback_saves_account(setup_lead, engine):
    client_id, _ = setup_lead
    with session_scope() as s:
        s.get(Client, client_id).unipile_account_id = ""
    api._engine = engine
    r = TestClient(api.app).get("/linkedin-connected?account_id=acc_NEW&state=tok123")
    assert "LinkedIn connected" in r.text
    with session_scope() as s:
        c = s.get(Client, client_id)
        assert c.unipile_account_id == "acc_NEW" and c.linkedin_status == "ok" and c.linkedin_connected_at
    assert TestClient(api.app).get("/linkedin-connected?error_type=user_cancelled").status_code == 400


def test_webhook_calls_use_the_service_key(monkeypatch):
    import httpx
    from closer.config import get_settings
    from closer.linkedin import UnipileClient
    monkeypatch.setattr(get_settings(), "unipile_service_key", "svc_key")
    seen = []

    def fake_request(method, url, headers=None, **kw):
        seen.append((url.rsplit("/v2", 1)[-1], headers["X-API-KEY"]))
        return httpx.Response(200, json={"data": []}, request=httpx.Request(method, url))

    monkeypatch.setattr(httpx, "request", fake_request)
    li = UnipileClient(dsn="https://api.unipile.com/v2", api_key="acct_key")
    li.list_webhooks()
    li.list_accounts()
    assert seen[0] == ("/webhooks/endpoints", "svc_key")
    assert seen[1][1] == "acct_key"


def test_files_are_sent_as_an_indexed_multipart_array(monkeypatch):
    import httpx
    from closer.linkedin import UnipileClient
    calls = []

    def fake_request(method, url, headers=None, **kw):
        calls.append((url.rsplit("/v2", 1)[-1], kw["data"], [p[0] for p in kw["files"]]))
        ok = kw["files"][0][0] == "attachments[0]"
        return httpx.Response(200 if ok else 400, json={"object": "MessageSent"} if ok else
                              {"detail": "body/attachments : Expected array"}, request=httpx.Request(method, url))

    monkeypatch.setattr(httpx, "request", fake_request)
    UnipileClient._multipart_ok = None
    li = UnipileClient(dsn="https://api.unipile.com/v2", api_key="k")
    li.send_message("acc_1", "chat_1", "Here it is.", force=True, files=[("demo.mp4", b"x" * 10, "video/mp4")])
    assert calls[0] == ("/acc_1/chats/chat_1/messages/send",
                        {"text": "Here it is.", "attachments[0][filename]": "demo.mp4",
                         "attachments[0][content_type]": "video/mp4"}, ["attachments[0][content]"])
    assert calls[1][2] == ["attachments[0]"]
    calls.clear()
    li.send_message("acc_1", "chat_1", "Again", force=True, files=[("demo.mp4", b"x", "video/mp4")])
    assert len(calls) == 1 and calls[0][2] == ["attachments[0]"]  # the working format is remembered
    UnipileClient._multipart_ok = None


def test_too_large_is_not_retried(monkeypatch):
    import httpx
    import pytest
    from closer.linkedin import LinkedInError, UnipileClient
    calls = []
    monkeypatch.setattr(httpx, "request", lambda m, u, headers=None, **kw: calls.append(1) or httpx.Response(
        413, json={"detail": "too large"}, request=httpx.Request(m, u)))
    with pytest.raises(LinkedInError):
        UnipileClient(dsn="https://api.unipile.com/v2", api_key="k").send_message(
            "acc_1", "c", "hi", force=True, files=[("a.mp4", b"x", "video/mp4")])
    assert len(calls) == 1


def test_people_search_can_filter_by_location(monkeypatch):
    import httpx
    from closer.linkedin import UnipileClient
    calls = []

    def fake_request(method, url, headers=None, **kw):
        calls.append((method, url.rsplit("/v2", 1)[-1], kw.get("params"), kw.get("json")))
        if "parameters" in url:
            return httpx.Response(200, json={"data": [{"id": "999", "name": "United Kingdom of Something"},
                                                      {"id": "101165590", "name": "United Kingdom"}]},
                                  request=httpx.Request(method, url))
        return httpx.Response(200, json={"data": []}, request=httpx.Request(method, url))

    monkeypatch.setattr(httpx, "request", fake_request)
    li = UnipileClient(dsn="https://api.unipile.com/v2", api_key="k")
    assert li.location_id("acc_1", "United Kingdom") == "101165590"  # exact name wins
    assert calls[0][2] == {"type": "LOCATION", "keywords": "United Kingdom", "limit": 10}
    li.search_people("acc_1", keywords="leadership coach", location_ids=["101165590"])
    assert calls[-1][3] == {"keywords": "leadership coach", "location": ["101165590"]}
