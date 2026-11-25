from closer.db import session_scope
from closer.engine import Engine
from closer.models import Client, Lead
from tests.conftest import FakeCRM


def person(pid, headline, source_type="keyword_search", signal=""):
    return {"id": pid, "public_identifier": pid, "name": f"Person {pid}", "headline": headline, "location": "",
            "profile_url": "", "is_connected": False, "source": source_type, "source_type": source_type,
            "signal": signal, "about": ""}


class FakeLinkedIn:
    """Lead sources with pagination, to test find_leads without Unipile."""

    def __init__(self):
        self.cursors_seen = []
        self.profile_reads = 0

    def search_posts(self, account_id, keywords, limit=10):
        return [{"social_id": "urn:li:activity:1", "text": "how do I start with AI?",
                 "author": person("author1", "Manager learning AI", "post_author", "Wrote a post: how do I start?")}]

    def post_comments(self, account_id, social_id, label, limit=50):
        return [person("commenter1", "HR Manager wants AI skills", "post_comment", "Commented: I need this!"),
                person("recruiter1", "Technical Recruiter", "post_comment", "Commented: great post")]

    def post_reactions(self, account_id, social_id, label, limit=50):
        return [person("liker1", "Ops Manager AI curious", "post_reaction", "Liked a post")]

    def creator_posts(self, account_id, creator, limit=3):
        return [{"social_id": "urn:li:activity:7", "text": "creator post", "creator": "Creator"}]

    def search_people(self, account_id, keywords="", limit=25, cursor=None, api="classic", search_url=""):
        self.cursors_seen.append(cursor)
        page = int(cursor or 0)
        return [person(f"kw{page}-{i}", "Manager exploring AI") for i in range(3)], str(page + 1)

    def send_invite(self, account_id, provider_id, note="", force=False):
        self.sent = getattr(self, "sent", []) + [("invite", provider_id, note)]

    def start_chat(self, account_id, provider_id, text, force=False, files=None):
        self.sent = getattr(self, "sent", []) + [("chat", provider_id, text)]
        self.files = getattr(self, "files", []) + [f[0] for f in files or []]
        return f"chat-{provider_id}"

    def send_message(self, account_id, chat_id, text, force=False, files=None):
        self.sent = getattr(self, "sent", []) + [("message", chat_id, text)]
        self.files = getattr(self, "files", []) + [f[0] for f in files or []]

    def get_profile(self, account_id, identifier):
        self.profile_reads += 1
        return {"about": "Leads a team of 12, wants to save time with AI", "headline": "", "location": "", "is_connected": False}


def make_client(**extra):
    with session_scope() as s:
        c = Client(name="Sara", active=True, offer="AI course", ideal_buyer="managers learning AI",
                   search_keywords="AI manager", unipile_account_id="acc-1", **extra)
        s.add(c)
        s.flush()
        return c.id


def test_sources_signals_and_exclusions():
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    cid = make_client(exclude_keywords="competitor")
    stats = engine.find_leads(cid)
    assert stats["excluded"] == 1  # the recruiter never reaches the AI
    assert stats["enriched"] >= 1 and li.profile_reads >= 1
    with session_scope() as s:
        leads = {lead.provider_id: lead for lead in s.query(Lead)}
    assert "recruiter1" not in leads
    c = leads["commenter1"]
    assert c.source_type == "post_comment" and c.intent_signal == "Commented: I need this!"
    assert c.about.startswith("Leads a team")
    assert c.score >= 7 and c.angle  # strong signal -> qualified with a personal angle


def test_search_continues_on_next_page_each_day():
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    cid = make_client()
    engine.find_leads(cid)
    engine.find_leads(cid)
    assert li.cursors_seen == [None, "1"]  # day 2 asks for page 2
    with session_scope() as s:
        state = s.get(Client, cid).search_state
        assert state["cursors"]["kw:AI manager"] == "2"
        assert "urn:li:activity:1" in state["used_posts"]  # same post is not mined twice


def test_client_exclude_keywords():
    engine = Engine(linkedin=FakeLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    cid = make_client(exclude_keywords="HR Manager")
    engine.find_leads(cid)
    with session_scope() as s:
        assert s.query(Lead).filter(Lead.provider_id == "commenter1").count() == 0


def test_backlog_pauses_searching():
    engine = Engine(linkedin=FakeLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    cid = make_client(daily_invite_cap=1, daily_message_cap=1)
    with session_scope() as s:
        for i in range(10):
            s.add(Lead(client_id=cid, provider_id=f"waiting{i}", status="new"))
    stats = engine.find_leads(cid)
    assert "skipped" in stats and stats["found"] == 0


def test_reply_rate_by_source_in_stats(engine, client_id):
    engine.find_leads(client_id)
    engine.send_outreach(client_id, pace=False)
    with session_scope() as s:
        stats = engine.client_stats(s, s.get(Client, client_id))
    assert stats["reply_rate_by_source"]


def test_profile_reads_are_paced_and_stop_on_rate_limit():
    from closer.linkedin import RateLimited

    class LimitedLinkedIn(FakeLinkedIn):
        calls = 0

        def get_profile(self, account_id, identifier):
            self.calls += 1
            if self.calls >= 2:
                raise RateLimited("429 Too Many Requests")
            return super().get_profile(account_id, identifier)

    pauses = []
    li = LimitedLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=pauses.append)
    stats = engine.find_leads(make_client())
    assert li.calls == 2 and stats["rate_limited"] is True  # stopped right after the first 429
    assert pauses and all(2 <= p <= 5 for p in pauses)  # a few seconds between profile reads
    assert stats["scored"] > 0  # leads are still scored and saved without the extra detail


def test_fill_leads_searches_in_rounds_until_enough_are_waiting(client_id):
    from closer.models import Lead, NEW
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    r = engine.fill_leads(client_id, target=8, max_rounds=5)
    assert r["rounds"] >= 2  # one round was not enough, it kept going
    with session_scope() as s:
        waiting = s.query(Lead).filter(Lead.client_id == client_id, Lead.status == NEW).count()
    assert waiting == r["waiting"] and (waiting >= 8 or r.get("stopped"))
    again = engine.fill_leads(client_id, target=waiting)
    assert again["rounds"] == 0  # already enough


def test_fill_leads_stops_after_a_rate_limit(client_id):
    from closer.linkedin import RateLimited

    class LimitedLinkedIn(FakeLinkedIn):
        def post_comments(self, account_id, social_id, label, limit=50):
            raise RateLimited("429 Too Many Requests")

    engine = Engine(linkedin=LimitedLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    r = engine.fill_leads(client_id, target=100, max_rounds=5)
    assert r["rounds"] == 1 and "rate limit" in r["stopped"]


def test_sellers_mode_searches_profiles_first_and_skips_likers(client_id):
    with session_scope() as s:
        s.get(Client, client_id).lead_mode = "sellers"
    calls = []

    class Recording(FakeLinkedIn):
        def search_people(self, *a, **k):
            calls.append("people")
            return super().search_people(*a, **k)

        def search_posts(self, *a, **k):
            calls.append("posts")
            return super().search_posts(*a, **k)

        def post_comments(self, *a, **k):
            calls.append("comments")
            return super().post_comments(*a, **k)

        def post_reactions(self, *a, **k):
            calls.append("reactions")
            return super().post_reactions(*a, **k)

    engine = Engine(linkedin=Recording(), crm_factory=FakeCRM, sleep=lambda _: None)
    stats = engine.find_leads(client_id)
    assert calls[0] == "people" and "posts" in calls
    assert "comments" not in calls and "reactions" not in calls
    assert stats["found"] > 0


def test_sellers_mode_scores_active_offers_not_engagement():
    from closer import prompts
    assert "NOT a reason for a low score" in prompts.INTENT_SELLERS
    assert "{intent_rule}" in prompts.SCORE_TASK


def test_target_locations_filter_searches_and_scoring(client_id):
    from closer import prompts
    with session_scope() as s:
        s.get(Client, client_id).target_locations = "United States, United Kingdom"
    seen, lookups = [], []

    class Loc(FakeLinkedIn):
        def location_id(self, account_id, name):
            lookups.append(name)
            return {"United States": "103644278", "United Kingdom": "101165590"}[name]

        def search_people(self, *a, **k):
            seen.append(k.get("location_ids"))
            return super().search_people(*a, **{x: v for x, v in k.items() if x != "location_ids"})

    engine = Engine(linkedin=Loc(), crm_factory=FakeCRM, sleep=lambda _: None)
    engine.find_leads(client_id)
    engine.find_leads(client_id, ignore_backlog=True)
    assert seen and all(ids == ["103644278", "101165590"] for ids in seen)
    assert lookups == ["United States", "United Kingdom"]  # looked up once, then remembered
    assert "{location_rule}" in prompts.SCORE_TASK
