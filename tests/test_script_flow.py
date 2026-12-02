"""The client's fixed script (Client.flow == "script"): note -> A -> B -> C (video) -> D, YES/NO, tags, caps, report."""

from datetime import timedelta

import pytest

from closer import alerts, cli, safety
from closer.db import session_scope, utcnow
from closer.engine import Engine, InboundMessage
from closer.models import Client, Lead, Message
from tests.conftest import FakeCRM
from tests.test_lead_finding import FakeLinkedIn


class ChatLinkedIn(FakeLinkedIn):
    def __init__(self):
        super().__init__()
        self.inbox = []

    def chat_messages(self, account_id, chat_id, limit=20):
        return list(reversed(self.inbox))

    def say(self, text):
        self.inbox.append({"id": f"m{len(self.inbox)}", "text": text, "sender_id": "ACoT", "is_sender": False,
                           "is_event": False, "timestamp": ""})


@pytest.fixture
def script_client(client_id, tmp_path):
    video = tmp_path / "AI_Closer_Demo_v2.mp4"
    video.write_bytes(b"\x00\x00\x00\x18ftypmp42 fake video")
    with session_scope() as s:
        c = s.get(Client, client_id)
        c.flow, c.demo_video_url, c.email = "script", str(video), "owner@example.com"
    return client_id


def new_lead(client_id, **kw):
    with session_scope() as s:
        lead = Lead(client_id=client_id, provider_id=kw.pop("provider_id", "ACoT"), name="Muhammad J.",
                    headline="Founder, AI cohort for managers", status=kw.pop("status", "new"), score=9, **kw)
        s.add(lead)
        s.flush()
        return lead.id


def tags(name="Muhammad J."):
    return [t for c in FakeCRM.calls if c[0] == "tags" and c[1] == name for t in c[2]]


def test_whole_script_with_a_test_lead(script_client):
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)

    # Day 1 note (already connected test profile -> sent as a chat message)
    result = engine.contact_test_lead(lead_id)
    assert result.startswith("sent (message): Hi Muhammad, saw your AI for managers. Quick question: where do most "
                             "of your students come from right now?")
    # A (no 2-day wait in the test)
    assert engine.script_next_now(lead_id).startswith("sent step A: Thanks for connecting, Muhammad.")
    assert engine.script_next_now(lead_id).startswith("nothing timed")

    # They answer the question -> B
    li.say("Mostly referrals and a bit of LinkedIn")
    lines = engine.check_test_replies(lead_id)
    assert lines[-1].startswith("AI answered (answered): Referrals are great. The catch is it only grows as fast as "
                                "your current students talk. That's why I built")
    assert "Can I send you a 50-sec video" in lines[-1] and "http" not in lines[-1]

    # Off-script question -> short answer + back to the video question, step stays B
    li.say("Does it post for me?")
    assert "can i send you the 50-sec video" in engine.check_test_replies(lead_id)[-1].lower()

    # Yes to the video -> C with the file attached
    li.say("sure, send it")
    assert engine.check_test_replies(lead_id)[-1].startswith("AI answered (wants_video): Here it is.")
    assert li.files == ["AI_Closer_Demo_v2.mp4"]
    assert "video-sent" in tags() and "answered" in tags()

    # No answer after the video -> D once
    assert engine.script_next_now(lead_id).startswith("sent step D: Hey Muhammad, did you get a chance")
    assert engine.script_next_now(lead_id).startswith("nothing timed")
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.script_step == "D" and lead.status == "replied"
        assert [m.kind for m in lead.messages if m.direction == "out"] == [
            "opener", "followup", "reply", "reply", "video", "followup"]


def test_yes_stops_the_bot_and_alerts_the_owner(script_client, monkeypatch):
    sent_alerts = []
    monkeypatch.setattr(alerts, "notify", lambda key, subject, text, client_email="", every_hours=6:
                        sent_alerts.append((subject, client_email, text)) or True)
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    before = len(li.sent)
    li.say("Looks good, can you hold a spot for me?")
    engine.check_test_replies(lead_id)
    assert len(li.sent) == before  # the AI does not answer - the owner closes
    assert [a[0] for a in sent_alerts] == ["New LinkedIn reply from Muhammad J.", "YES from Muhammad J. - close now"]
    assert sent_alerts[1][1] == "owner@example.com" and "hold a spot" in sent_alerts[1][2]
    assert "yes" in tags()
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        assert lead.needs_human and lead.status == "interested"
    li.say("hello?")
    engine.check_test_replies(lead_id)
    assert len(li.sent) == before  # stays stopped


def test_no_stops_for_good(script_client):
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    before = len(li.sent)
    li.say("Thanks, but not interested")
    engine.check_test_replies(lead_id)
    assert li.sent[before:] == [("message", "chat-ACoT", "Thank you, Muhammad. All the best!")] and "no" in tags()
    li.say("ok bye")
    engine.check_test_replies(lead_id)
    assert len(li.sent) == before + 1  # nothing after the goodbye
    with session_scope() as s:
        assert s.get(Lead, lead_id).status == "lost"


def test_missing_video_goes_to_the_owner_instead_of_sending_here_it_is(script_client):
    with session_scope() as s:
        s.get(Client, script_client).demo_video_url = ""
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    li.say("sure, send it")
    assert "held_video" in engine.check_test_replies(lead_id)[-1]
    assert not any("Here it is" in m[2] for m in li.sent)


def test_real_lead_invite_accept_then_a_after_two_days(script_client):
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client)
    assert engine.send_outreach(script_client, pace=False) == 1
    assert li.sent[-1][0] == "invite" and li.sent[-1][2].startswith("Hi Muhammad, saw your AI for managers.")
    assert "invited" in tags()
    with session_scope() as s:
        assert s.get(Lead, lead_id).script_step == "note"

    assert engine.handle_accepted("acc-1", "ACoT")
    assert "accepted" in tags()
    assert engine.run_followups(script_client)["followups"] == 0  # not 2 days yet
    with session_scope() as s:
        s.get(Lead, lead_id).connected_at = utcnow() - timedelta(days=2, hours=1)
    assert engine.run_followups(script_client)["followups"] == 1
    assert li.sent[-1][2] == ("Thanks for connecting, Muhammad. Quick question: where do most of your students "
                              "come from right now?")
    assert engine.run_followups(script_client)["followups"] == 0  # A only once


def test_accepted_without_note_gets_a_right_away(script_client):
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, status="invited", is_connected=True)
    assert engine.send_outreach(script_client, pace=False) == 1
    assert li.sent[-1][2].startswith("Thanks for connecting, Muhammad.")
    with session_scope() as s:
        assert s.get(Lead, lead_id).script_step == "A"


def test_inbound_reply_on_server_answers_with_b(script_client):
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, status="contacted", is_connected=True, chat_id="chat-T", script_step="A")
    lid, mid = engine.handle_inbound(InboundMessage(account_id="acc-1", chat_id="chat-T", sender_provider_id="ACoT",
                                                    text="From my newsletter mostly", message_id="x1"))
    assert lid == lead_id
    assert engine.respond_to_lead(lid, mid, delay=False) == "replied:answered"
    assert li.sent[-1][2].startswith("Referrals are great. The catch is it only grows as fast as your current students")


def test_weekly_invite_cap_of_100(script_client):
    with session_scope() as s:
        c = s.get(Client, script_client)
        c.daily_invite_cap = 25
        lead_id = new_lead(script_client)
        for i in range(100):
            s.add(Message(lead_id=lead_id, client_id=c.id, direction="out", kind="invite", text="",
                          created_at=utcnow() - timedelta(days=1 + i % 5)))
        s.flush()
        assert safety.remaining_invites(s, c) == 0
        assert safety.invite_cap(c) == 25  # no warm-up set in the fixture


def test_daily_report_numbers(script_client, capsys):
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    li.say("Referrals")
    engine.check_test_replies(lead_id)
    li.say("ok send it")
    engine.check_test_replies(lead_id)
    text = engine.daily_report(script_client, send=False)
    assert "Answered: 1" in text and "Videos sent: 1" in text and "YES: 0" in text
    assert cli.main(["daily-report", str(script_client)]) == 0
    assert "Invites sent: 0" in capsys.readouterr().out


def test_demo_video_shipped_with_the_code_is_found(script_client):
    with session_scope() as s:
        c = s.get(Client, script_client)
        c.demo_video_url = "media/AI_Closer_Demo_v2.mp4"
        files = Engine(linkedin=FakeLinkedIn(), crm_factory=FakeCRM)._demo_video(c)
    name, data, mime = files[0]
    assert name == "AI_Closer_Demo_v2.mp4" and mime == "video/mp4" and 0 < len(data) < 20 * 1024 * 1024


def test_send_test_video_right_away(script_client):
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    assert engine.send_test_video(lead_id).startswith("sent (message + video AI_Closer_Demo_v2.mp4): Here it is")
    assert li.files == ["AI_Closer_Demo_v2.mp4"] and "video-sent" in tags()
    with session_scope() as s:
        assert s.get(Lead, lead_id).script_step == "C"
    assert engine.script_next_now(lead_id).startswith("sent step D")  # D can be shown right after


def test_video_falls_back_to_a_link_when_every_attachment_format_is_refused(script_client, monkeypatch):
    from closer.config import get_settings
    from closer.linkedin import FilesRefused
    monkeypatch.setattr(get_settings(), "public_base_url", "https://closer.example.com")

    class RefusingLinkedIn(FakeLinkedIn):
        def send_message(self, account_id, chat_id, text, force=False, files=None):
            if files:
                raise FilesRefused("body/attachments : Expected array")
            return super().send_message(account_id, chat_id, text, force)

    li = RefusingLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    with session_scope() as s:
        s.get(Client, script_client).demo_video_url = "media/AI_Closer_Demo_v2.mp4"
    lead_id = new_lead(script_client, is_test=True, is_connected=True, chat_id="chat-T")
    result = engine.send_test_video(lead_id)
    assert result.startswith("sent (message + video as a link")
    assert li.sent[-1][2].endswith("\nhttps://closer.example.com/media/AI_Closer_Demo_v2.mp4")


def test_media_folder_is_served(script_client):
    from fastapi.testclient import TestClient
    from closer.api import app
    r = TestClient(app).get("/media/AI_Closer_Demo_v2.mp4")
    assert r.status_code == 200 and r.headers["content-type"] == "video/mp4"


def test_test_alert_sends_a_yes_email(script_client, monkeypatch):
    from closer.config import get_settings
    emails = []
    monkeypatch.setattr(alerts, "send_email", lambda to, subject, text: emails.append((to, subject, text)) or True)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine = Engine(linkedin=FakeLinkedIn(), crm_factory=FakeCRM, sleep=lambda _: None)
    assert engine.send_test_alert(lead_id).startswith("not sent")  # no channel configured
    monkeypatch.setattr(get_settings(), "resend_api_key", "re_test")
    assert "email to owner@example.com" in engine.send_test_alert(lead_id)
    assert any(e[1] == "TEST - YES from Muhammad J. - close now" and e[0] == ["owner@example.com"] for e in emails)
    with session_scope() as s:
        assert not s.get(Lead, lead_id).needs_human  # the conversation is untouched


def test_check_accepted_without_webhook_then_a_goes_out(script_client):
    class RelLinkedIn(FakeLinkedIn):
        def recent_relations(self, account_id, limit=100):
            return [{"id": "someone-else", "public_identifier": "x"}, {"id": "ACoT", "public_identifier": "muh"}]

    li = RelLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, status="invited")  # request sent without a note
    assert engine.check_accepted(script_client) == 1
    assert engine.check_accepted(script_client) == 0  # already known
    assert "accepted" in tags()
    assert engine.send_outreach(script_client, pace=False) == 1  # step A right after acceptance
    assert li.sent[-1][2].startswith("Thanks for connecting, Muhammad.")
    with session_scope() as s:
        assert s.get(Lead, lead_id).script_step == "A"


def test_status_explains_why_fewer_invites(script_client, capsys):
    assert cli.main(["status"]) == 0
    out = capsys.readouterr().out
    assert "Mode:       TEST (DRY_RUN)" in out and "DRY_RUN=true" in out and "This week:  invites 0/100" in out


def test_send_now_refuses_in_dry_run_and_sends_when_live(script_client, monkeypatch, capsys):
    from closer.config import get_settings
    assert cli.main(["send-now", str(script_client)]) == 1
    assert "DRY_RUN=true" in capsys.readouterr().out
    new_lead(script_client)
    monkeypatch.setattr(get_settings(), "dry_run", False)
    sent = []
    monkeypatch.setattr(Engine, "send_outreach", lambda self, cid, max_sends=None, pace=True: sent.append(max_sends) or 1)
    assert cli.main(["send-now", str(script_client), "--count", "25"]) == 0
    assert sent == [25] and "Done: 1" in capsys.readouterr().out


def test_note_limit_is_remembered_until_next_month(script_client):
    from closer.linkedin import LinkedInError

    class NoNotes(FakeLinkedIn):
        refused = 0

        def send_invite(self, account_id, provider_id, note="", force=False):
            if note:
                NoNotes.refused += 1
                raise LinkedInError('403: {"type":"provider/usage_limit_reached","detail":"You have reached the '
                                    'limit for custom messages."}')
            return super().send_invite(account_id, provider_id, note, force)

    li = NoNotes()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    new_lead(script_client, provider_id="ACo1")
    new_lead(script_client, provider_id="ACo2")
    new_lead(script_client, provider_id="ACo3")
    assert engine.send_outreach(script_client, pace=False) == 3
    assert NoNotes.refused == 1  # only the first lead tried a note; the rest went without one
    assert [x[2] for x in li.sent if x[0] == "invite"] == ["", "", ""]
    with session_scope() as s:
        c = s.get(Client, script_client)
        assert not engine.notes_allowed(c)
        c.search_state = {**c.search_state, "notes_blocked_until": "2000-01-01T00:00:00"}
        assert engine.notes_allowed(c)  # a new month: notes are tried again


def test_video_with_first_dm_option(script_client):
    with session_scope() as s:
        s.get(Client, script_client).script = {"video_with_first_dm": True}
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, status="invited", is_connected=True)  # accepted a request without a note
    assert engine.send_outreach(script_client, pace=False) == 1
    assert li.sent[-1][2].startswith("Thanks for connecting, Muhammad.")
    assert li.files == ["AI_Closer_Demo_v2.mp4"] and "video-sent" in tags()
    with session_scope() as s:
        assert s.get(Lead, lead_id).script_step == "C"  # continues from 'after the video'
    li.say("Interesting, does it work for coaches too?")
    lid, mid = engine.handle_inbound(InboundMessage(account_id="acc-1", chat_id="chat-ACoT", sender_provider_id="ACoT",
                                                    text="Interesting, does it work for coaches too?", message_id="q1"))
    assert engine.respond_to_lead(lid, mid, delay=False) == "replied:question"
    assert "want me to hold one of the 10 spots for you?" in li.sent[-1][2].lower()
    assert li.files == ["AI_Closer_Demo_v2.mp4"]  # the video is not sent twice


def test_video_option_is_off_by_default(script_client):
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    new_lead(script_client, status="invited", is_connected=True)
    engine.send_outreach(script_client, pace=False)
    assert getattr(li, "files", []) == []


def test_coaches_get_clients_and_coaches_never_both(script_client):
    from closer import script
    coach = Lead(name="Ana Lee", headline="Executive coach for new managers")
    creator = Lead(name="Tom Ray", headline="Instructor - AI cohort on Maven")
    assert script.audience(coach) == ("clients", "coaches")
    assert script.audience(creator) == ("students", "course creators")
    note = script.prefill(script.DEFAULT_SCRIPT["note"], coach)
    assert "{" not in note.replace("{topic}", "")
    assert "your clients come from" in note and "brings coaches new clients" in note
    assert "students" not in note and "course creators" not in note
    a = script.fill_name(script.DEFAULT_SCRIPT["A"], creator)
    assert a == "Thanks for connecting, Tom. Quick question: where do most of your students come from right now?"


def test_client_message_order_texts(script_client):
    from closer import script
    t = script.DEFAULT_SCRIPT
    assert t["D"] == "Hey {Name}, did you get a chance to watch it? Curious what you think."
    assert t["no"] == "Thank you, {Name}. All the best!"
    assert t["B"].startswith("{1 line about their answer}. The catch is it only grows as fast as your current")
    assert "locked for life, and I handle the whole setup. Want me to hold one for you?" in t["C"]
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    assert len(li.sent[-1][2]) <= 200  # the note fits LinkedIn's limit
    li.say("Mostly referrals")
    engine.check_test_replies(lead_id)
    li.say("sure, send it")
    out = engine.check_test_replies(lead_id)[-1]
    assert "For your AI cohort, it would find people" in out and "alongside your referrals" in out
    assert li.files == ["AI_Closer_Demo_v2.mp4"]


def test_client_warmup_days_zero_gives_the_full_limit_now(script_client):
    from closer import safety
    with session_scope() as s:
        c = s.get(Client, script_client)
        c.daily_invite_cap, c.linkedin_connected_at = 20, utcnow()  # connected today
        assert safety.invite_cap(c) < 20 or safety.warmup_length(c) == 0  # global warm-up would start low
        c.warmup_days = 0
        assert safety.invite_cap(c) == 20


def test_server_reads_new_replies_without_webhook_and_emails_the_owner(script_client, monkeypatch):
    sent_alerts = []
    monkeypatch.setattr(alerts, "notify", lambda key, subject, text, client_email="", every_hours=6:
                        sent_alerts.append((subject, client_email, text)) or True)

    class Inbox(ChatLinkedIn):
        def recent_chats(self, account_id, limit=30):
            return [{"id": "chat-ACoT", "user_id": "ACoT", "last_message_at": "", "last_from_me": False},
                    {"id": "chat-friend", "user_id": "ACoFriend", "last_message_at": "", "last_from_me": False},
                    {"id": "chat-x", "user_id": "ACoX", "last_message_at": "", "last_from_me": True}]

    li = Inbox()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, status="contacted", is_connected=True, chat_id="chat-ACoT", script_step="A")
    li.say("Mostly from my newsletter")
    assert engine.check_replies(script_client) == 1
    assert li.sent[-1][2].startswith("Referrals are great. The catch is")  # the AI answered (step B)
    assert sent_alerts[0][0] == "New LinkedIn reply from Muhammad J." and "Mostly from my newsletter" in sent_alerts[0][2]
    assert engine.check_replies(script_client) == 0  # nothing new: no second answer, no second email
    with session_scope() as s:
        assert s.get(Lead, lead_id).script_step == "B"


def test_reply_email_not_sent_twice_to_the_same_address(monkeypatch):
    from closer.config import get_settings
    emails = []
    monkeypatch.setattr(alerts, "send_email", lambda to, subject, text: emails.append(to) or True)
    monkeypatch.setattr(get_settings(), "alert_email", "Owner@Example.com")
    alerts.notify("k-1", "s", "t", client_email="owner@example.com", every_hours=0)
    assert emails == [["Owner@Example.com"]]


def test_test_video_with_own_short_text(script_client):
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    own = "Canada, nice! Here's a quick 50-sec video of how it works. Curious what you think?"
    assert engine.send_test_video(lead_id, text=own).startswith("sent (message + video AI_Closer_Demo_v2.mp4): Canada")
    assert li.sent[-1][2] == own and li.files == ["AI_Closer_Demo_v2.mp4"]
    li2 = FakeLinkedIn()
    engine2 = Engine(linkedin=li2, crm_factory=FakeCRM, sleep=lambda _: None)
    lead2 = new_lead(script_client, provider_id="ACoT2", is_test=True, is_connected=True)
    engine2.send_test_video(lead2)
    assert "{" not in li2.sent[-1][2]  # never sends unfilled placeholders


def test_test_video_only(script_client):
    li = FakeLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    assert engine.send_test_video(lead_id, video_only=True) == "sent (video only, AI_Closer_Demo_v2.mp4)"
    assert li.sent[-1][2] == "" and li.files == ["AI_Closer_Demo_v2.mp4"]


def test_friendly_reply_is_never_treated_as_no(script_client):
    from closer.brain import FakeBrain, ScriptDecision

    class MisreadingBrain(FakeBrain):
        calls = 0

        def decide_script(self, client, lead, step_context, next_question, templates, feedback=""):
            MisreadingBrain.calls += 1
            if not feedback:  # first answer: wrongly reads "ok thanks ... interesting" as a polite no
                return ScriptDecision(intent="no", reply="", needs_human=False, human_reason="")
            return ScriptDecision(intent="other", reply="Glad you liked it! Want me to hold one of the 10 spots for you?",
                                  needs_human=False, human_reason="")

    li = ChatLinkedIn()
    engine = Engine(brain=MisreadingBrain(), linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    li.say("okay thanks i see video is interesting okay")
    engine.check_test_replies(lead_id)
    assert li.sent[-1][2] == "Glad you liked it! Want me to hold one of the 10 spots for you?"
    assert "All the best" not in " ".join(x[2] for x in li.sent)
    with session_scope() as s:
        assert s.get(Lead, lead_id).status != "lost"


def test_reopen_after_a_wrong_no(script_client):
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True, chat_id="chat-ACoT", script_step="C")
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        s.add(Message(lead_id=lead_id, client_id=lead.client_id, direction="in", kind="inbound",
                      text="great video, thanks"))
        lead.status, lead.last_inbound_at = "lost", utcnow()  # closed by mistake
    assert engine.reopen_lead(lead_id).startswith("reopened - AI:")
    with session_scope() as s:
        assert s.get(Lead, lead_id).status != "lost"
    assert engine.reopen_lead(lead_id).startswith("lead is")  # only closed leads can be reopened


def test_preview_reply_sends_and_saves_nothing(script_client):
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    sent_before = len(li.sent)
    li.say("Mostly referrals")
    out = engine.preview_reply(lead_id)
    assert "Their last message: Mostly referrals" in out and "AI understands: answered" in out
    assert "Message:\nReferrals are great. The catch is" in out
    assert len(li.sent) == sent_before  # nothing sent
    with session_scope() as s:
        assert [m.direction for m in s.get(Lead, lead_id).messages] == ["out"]  # nothing saved


def test_send_own_message_exactly_as_written(script_client):
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True, chat_id="chat-ACoT")
    text = "Glad you liked it! Want me to hold one of the 10 spots for you?"
    assert engine.send_own_message(lead_id, text) == f"sent to Muhammad J.: {text}"
    assert li.sent[-1] == ("message", "chat-ACoT", text)
    with session_scope() as s:
        lead = s.get(Lead, lead_id)
        lead.status = "lost"
    assert engine.send_own_message(lead_id, "hi").startswith("not sent")


def test_asking_for_the_owners_email_hands_over_like_yes(script_client, monkeypatch):
    from closer import prompts
    assert "ask\n  for the owner's contact (email, phone number, a call or a meeting)" in prompts.SCRIPT_REPLY_TASK
    alerts_sent = []
    monkeypatch.setattr(alerts, "notify", lambda key, subject, text, client_email="", every_hours=6:
                        alerts_sent.append(subject) or True)
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    before = len(li.sent)
    li.say("okay alright Alin, can u send me u email")
    engine.check_test_replies(lead_id)
    assert len(li.sent) == before and "YES from Muhammad J. - close now" in alerts_sent


def test_email_conversations_digest(script_client, monkeypatch, capsys):
    from closer.config import get_settings
    li = ChatLinkedIn()
    engine = Engine(linkedin=li, crm_factory=FakeCRM, sleep=lambda _: None)
    lead_id = new_lead(script_client, is_test=True, is_connected=True)
    engine.contact_test_lead(lead_id)
    li.say("Mostly referrals")
    engine.check_test_replies(lead_id)
    new_lead(script_client, provider_id="ACoSilent")  # never contacted: not in the digest
    text, n = engine.conversations_digest(script_client)
    assert n == 1 and "Muhammad J. - Replied (test)" in text and "Muhammad: Mostly referrals" in text
    assert "You (AI): Referrals are great. The catch is" in text
    emails = []
    monkeypatch.setattr(alerts, "send_email", lambda to, subject, body: emails.append((to, subject)) or True)
    monkeypatch.setattr(get_settings(), "alert_email", "Owner@example.com")
    assert cli.main(["email-conversations", str(script_client)]) == 0
    assert emails == [(["Owner@example.com"], "AI Closer - 1 LinkedIn conversation(s)")]  # same address only once
    assert "Emailed to" in capsys.readouterr().out
