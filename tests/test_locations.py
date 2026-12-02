"""US/UK targeting: the location check, no invitations outside, withdrawing old ones, clear GHL notes."""

import pytest

from closer.db import session_scope
from closer.engine import Engine
from closer.geo import location_matches
from closer.models import Client, Lead
from tests.conftest import FakeCRM
from tests.test_lead_finding import FakeLinkedIn

T = ["United States", "United Kingdom"]


@pytest.mark.parametrize("loc,expected", [
    ("Austin, Texas, United States", True),
    ("London Area, United Kingdom", True),
    ("Greater London", True),
    ("San Francisco Bay Area", True),
    ("Manchester, England, United Kingdom", True),
    ("New York, New York, United States", True),
    ("Bengaluru, Karnataka, India", False),
    ("London, Ontario, Canada", False),
    ("Lahore, Punjab, Pakistan", False),
    ("Dubai, United Arab Emirates", False),
    ("", None),
    ("Lahore", None),
])
def test_location_matches(loc, expected):
    assert location_matches(loc, T) is expected


@pytest.fixture
def us_uk_client(client_id):
    with session_scope() as s:
        c = s.get(Client, client_id)
        c.target_locations, c.flow = "United States, United Kingdom", "script"
    return client_id


def lead(client_id, pid, location, status="new"):
    with session_scope() as s:
        x = Lead(client_id=client_id, provider_id=pid, name=f"Person {pid}", location=location, status=status,
                 score=9, public_identifier=pid.lower())
        s.add(x)
        s.flush()
        return x.id


def test_no_invitations_outside_the_target_countries(us_uk_client):
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    india = lead(us_uk_client, "ACoIN", "Pune, Maharashtra, India")
    uk = lead(us_uk_client, "ACoUK", "Leeds, England, United Kingdom")
    unknown = lead(us_uk_client, "ACoXX", "")
    assert engine.send_outreach(us_uk_client, pace=False) == 2
    invited = [x[1] for x in li.sent if x[0] == "invite"]
    assert invited == ["ACoUK", "ACoXX"] or sorted(invited) == ["ACoUK", "ACoXX"]
    with session_scope() as s:
        assert s.get(Lead, india).status == "disqualified"
        assert s.get(Lead, uk).status == "invited" and s.get(Lead, unknown).status == "invited"


def test_find_leads_drops_people_clearly_elsewhere(us_uk_client):
    class Mixed(FakeLinkedIn):
        def location_id(self, account_id, name):
            return "1"

        def get_profile(self, account_id, identifier):
            p = super().get_profile(account_id, identifier)
            p["location"] = "Karachi, Sindh, Pakistan" if identifier.endswith("0") else "Boston, Massachusetts, United States"
            return p

        def search_people(self, *a, **k):
            return super().search_people(*a, **{x: v for x, v in k.items() if x != "location_ids"})

    engine = Engine(linkedin=Mixed(), crm_factory=FakeCRM, sleep=lambda _: None)
    stats = engine.find_leads(us_uk_client)
    assert stats["excluded"] > 0
    with session_scope() as s:
        kept = s.query(Lead).filter(Lead.client_id == us_uk_client, Lead.status == "new").all()
        assert all("Pakistan" not in (x.location or "") for x in kept)


def test_withdraw_invites_outside_targets(us_uk_client):
    cancelled = []

    class Pending(FakeLinkedIn):
        def sent_invitations(self, account_id, max_pages=10):
            return [{"id": "inv-1", "user_id": "ACoIN", "public_identifier": "acoin", "name": "x"},
                    {"id": "inv-2", "user_id": "ACoUS", "public_identifier": "acous", "name": "y"}]

        def cancel_invitation(self, account_id, request_id, force=False):
            cancelled.append(request_id)

    india = lead(us_uk_client, "ACoIN", "Delhi, India", status="invited")
    us = lead(us_uk_client, "ACoUS", "Denver, Colorado, United States", status="invited")
    engine = Engine(linkedin=Pending(), crm_factory=FakeCRM, sleep=lambda _: None)
    preview = engine.withdraw_off_target_invites(us_uk_client)
    assert preview == ["would withdraw: Person ACoIN - Delhi, India"] and cancelled == []
    done = engine.withdraw_off_target_invites(us_uk_client, apply=True)
    assert done == ["withdrawn: Person ACoIN - Delhi, India"] and cancelled == ["inv-1"]
    with session_scope() as s:
        assert s.get(Lead, india).status == "lost" and s.get(Lead, us).status == "invited"


def test_ghl_note_says_what_was_sent_and_what_follows(us_uk_client):
    from closer.linkedin import LinkedInError

    class NoNotes(FakeLinkedIn):
        def send_invite(self, account_id, provider_id, note="", force=False):
            if note:
                raise LinkedInError("You have reached the limit for custom messages.")
            return super().send_invite(account_id, provider_id, note, force)

    FakeCRM.calls = []
    engine = Engine(linkedin=NoNotes(), crm_factory=FakeCRM, sleep=lambda _: None)
    lead(us_uk_client, "ACoUK", "Bristol, England, United Kingdom")
    engine.send_outreach(us_uk_client, pace=False)
    notes = [c[2] for c in FakeCRM.calls if c[0] == "note"]
    assert any("without a note" in n and "When they accept, the AI sends this first message:\nThanks for connecting"
               in n for n in notes)
    assert not any(n.startswith("AI sent first message") for n in notes)


def test_status_shows_the_last_search(client_id, capsys):
    from closer import cli
    from closer.jobs import build_scheduler
    engine = Engine(linkedin=FakeLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    stats = engine.find_leads(client_id)
    assert cli.main(["status"]) == 0
    out = capsys.readouterr().out
    assert f"found {stats['found']}" in out and f"good (7+) {stats['qualified']}" in out
    job = build_scheduler(engine).get_job("find_leads")
    assert "5,9,12" in str(job.trigger)  # three searches a day


def test_waiting_lists_leads_with_location_check(us_uk_client, capsys):
    from closer import cli
    lead(us_uk_client, "ACoUK", "Leeds, England, United Kingdom")
    lead(us_uk_client, "ACoIN", "Pune, India")
    assert cli.main(["waiting", str(us_uk_client)]) == 0
    out = capsys.readouterr().out
    assert "[OK ]" in out and "Leeds" in out and "[OUT]" in out and "skipped automatically" in out


def test_owner_test_leads_ignore_the_country_filter(us_uk_client):
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        x = Lead(client_id=us_uk_client, provider_id="ACoTEST", name="Test Friend", location="Lahore, Pakistan",
                 status="new", score=10, is_test=True)
        s.add(x)
        s.flush()
        test_id = x.id
    assert engine.send_outreach(us_uk_client, pace=False) == 1
    with session_scope() as s:
        assert s.get(Lead, test_id).status == "invited"
