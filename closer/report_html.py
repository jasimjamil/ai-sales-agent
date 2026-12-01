"""One-page HTML report to show a client what their AI Closer is doing:
numbers, the real leads it found (and why), and the exact messages it will send.

    python -m closer.cli client-report 1 --out report.html
"""

import html
from datetime import timedelta

from sqlalchemy import func, select

from . import safety
from .brain import BrainError
from .config import get_settings
from .db import session_scope, utcnow
from .engine import Engine, QualityFailed
from .models import DISQUALIFIED, INTERESTED, LINK_SENT, NEW, Client, Lead, Message

STATUS_LABEL = {"new": "New lead", "invited": "Invitation sent", "contacted": "Contacted", "replied": "Replied",
                "interested": "Interested", "link_sent": "Checkout link sent", "won": "Won", "lost": "Lost",
                "opted_out": "Opted out"}


def e(text) -> str:
    return html.escape(str(text or ""))


def build_client_report(client_id: int, out_path: str, sample_count: int = 3) -> int:
    engine = Engine()
    s = get_settings()
    with session_scope() as session:
        client = session.get(Client, client_id)
        if not client:
            print("Client not found")
            return 1
        since = utcnow() - timedelta(days=30)

        def count(model, *conds):
            return session.execute(select(func.count(model.id)).where(*conds)).scalar_one()

        checked = count(Lead, Lead.client_id == client.id)
        qualified = count(Lead, Lead.client_id == client.id, Lead.status != DISQUALIFIED)
        contacted = count(Lead, Lead.client_id == client.id, Lead.first_contact_at.is_not(None))
        replied = session.execute(select(func.count(func.distinct(Message.lead_id))).where(
            Message.client_id == client.id, Message.direction == "in")).scalar_one()
        hot = count(Lead, Lead.client_id == client.id, Lead.status.in_((INTERESTED, LINK_SENT)))
        clicks = count(Message, Message.client_id == client.id, Message.kind == "click")
        won = count(Lead, Lead.client_id == client.id, Lead.status == "won")
        found_30 = count(Lead, Lead.client_id == client.id, Lead.created_at >= since, Lead.status != DISQUALIFIED)

        leads = session.execute(select(Lead).where(Lead.client_id == client.id, Lead.status != DISQUALIFIED,
                                                   Lead.is_test.is_(False))
                                .order_by(Lead.score.desc(), Lead.id.desc()).limit(12)).scalars().all()
        convos = session.execute(select(Lead).where(Lead.client_id == client.id, Lead.last_inbound_at.is_not(None))
                                 .order_by(Lead.last_inbound_at.desc()).limit(3)).scalars().all()

        warm = safety.warmup_day(client)
        wdays = safety.warmup_length(client)
        caps = f"{safety.invite_cap(client)} invitations + {safety.message_cap(client)} messages per day"
        mode = "Test mode - nothing is sent yet" if s.dry_run else "Live - the AI is sending messages"
        li_ok = bool(client.unipile_account_id) and client.linkedin_status != "disconnected"

        # Sample messages for the best leads that haven't been contacted yet (written now by Claude, not sent)
        samples = []
        for lead in [x for x in leads if x.status == NEW][:sample_count]:
            print(f"Writing sample messages for {lead.name}...", flush=True)
            try:
                note = engine._checked(lead, "linkedin", "invite",
                                       lambda fb, ld=lead: engine.brain.write_opener(client, ld, True, feedback=fb))
                follow = engine.brain.write_followup(client, lead, 1, len(s.followup_schedule), 2)
            except (BrainError, QualityFailed) as err:
                print("  skipped:", err)
                continue
            samples.append((lead, note, follow))

        rows = "".join(
            f"<tr><td><a href='{e(x.profile_url)}' target='_blank' rel='noopener'>{e(x.name)}</a>"
            f"<div class='sub'>{e(x.headline)}</div></td>"
            f"<td>{e(x.intent_signal or x.source)}</td>"
            f"<td><span class='score'>{x.score}/10</span><div class='sub'>{e(x.score_reason)}</div></td>"
            f"<td><span class='pill'>{e(STATUS_LABEL.get(x.status, x.status))}</span></td></tr>" for x in leads)
        sample_html = "".join(
            f"<div class='card'><div class='who'><b>{e(lead.name)}</b> · {e(lead.headline)}</div>"
            f"<p class='why'>Why now: {e(lead.intent_signal or lead.source)}</p>"
            f"<p class='label'>Connection request note</p><div class='bubble'>{e(note)}</div>"
            f"<p class='label'>Follow-up on day 2 if no reply</p><div class='bubble'>{e(follow)}</div></div>"
            for lead, note, follow in samples) or "<p class='sub'>No new leads waiting right now.</p>"
        convo_html = "".join(
            "<div class='card'><div class='who'><b>" + e(c.name) + "</b> · " + e(STATUS_LABEL.get(c.status, c.status))
            + "</div>" + "".join(
                f"<div class='bubble {'in' if m.direction == 'in' else ''}'>{e(m.text)}</div>"
                for m in [m for m in c.messages if m.direction in ("in", "out") and m.text][-6:]) + "</div>"
            for c in convos) or "<p class='sub'>No replies yet - they appear here as soon as people answer.</p>"

    stat = lambda n, label: f"<div class='stat'><b>{n}</b><span>{label}</span></div>"  # noqa: E731
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>AI Closer report - {e(client.name)}</title>
<style>
body{{margin:0;font-family:Inter,system-ui,-apple-system,sans-serif;background:#F7F8FB;color:#0B1220;line-height:1.5}}
.wrap{{max-width:1040px;margin:0 auto;padding:40px 24px}}
h1{{font-size:34px;margin:0 0 6px}} h2{{font-size:22px;margin:40px 0 14px}}
.sub{{color:#5B6473;font-size:13px}}
.chips{{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}}
.chip{{background:#fff;border:1px solid #E6E8EE;border-radius:999px;padding:7px 12px;font-size:13px}}
.chip.ok{{background:#E7F8EF;border-color:#B7EBD0}} .chip.warn{{background:#FFF4E5;border-color:#FFD8A8}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
.stat{{background:#fff;border:1px solid #E6E8EE;border-radius:16px;padding:18px;display:flex;flex-direction:column}}
.stat b{{font-size:28px}} .stat span{{color:#5B6473;font-size:13px}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid #E6E8EE;border-radius:16px;overflow:hidden}}
th,td{{text-align:left;padding:12px 14px;border-bottom:1px solid #EEF0F4;vertical-align:top;font-size:14px}}
th{{background:#F2F4F8;font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:#5B6473}}
a{{color:#2F5BFF;text-decoration:none;font-weight:600}}
.score{{font-weight:700}} .pill{{background:#EEF2FF;color:#1E3FD8;border-radius:999px;padding:4px 10px;font-size:12px;font-weight:600;white-space:nowrap}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}}
.card{{background:#fff;border:1px solid #E6E8EE;border-radius:16px;padding:18px}}
.who{{font-size:14px;margin-bottom:6px}} .why{{font-size:13px;color:#5B6473;margin:0 0 12px}}
.label{{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:#5B6473;margin:12px 0 6px}}
.bubble{{background:#2F5BFF;color:#fff;border-radius:14px;padding:10px 13px;font-size:14px;margin:6px 0}}
.bubble.in{{background:#F2F4F8;color:#0B1220}}
ol{{background:#fff;border:1px solid #E6E8EE;border-radius:16px;padding:18px 18px 18px 38px}} li{{margin:6px 0}}
@media(max-width:700px){{.stats{{grid-template-columns:1fr 1fr}} th:nth-child(2),td:nth-child(2){{display:none}}}}
</style></head><body><div class="wrap">
<p class="sub">DCL AI Closer · report of {utcnow().strftime('%d %b %Y')}</p>
<h1>{e(client.name)}: what your AI Closer is doing</h1>
<div class="chips">
<span class="chip {'ok' if li_ok else 'warn'}">LinkedIn: {'connected' if li_ok else 'not connected'}</span>
<span class="chip {'ok' if client.ghl_token else 'warn'}">CRM (GoHighLevel): {'connected' if client.ghl_token else 'not connected'}</span>
<span class="chip {'warn' if s.dry_run else 'ok'}">{e(mode)}</span>
<span class="chip">Safe limits: {e(caps)}{f' (warm-up day {warm}/{wdays})' if warm is not None and warm < wdays else ''}</span>
</div>
<div class="stats">
{stat(checked, "LinkedIn profiles checked by the AI")}{stat(qualified, "good-fit leads selected")}
{stat(contacted, "people contacted")}{stat(replied, "people replied")}
{stat(hot, "hot leads now")}{stat(clicks, "checkout link clicks")}{stat(won, "sales")}{stat(found_30, "new leads in the last 30 days")}
</div>

<h2>Who the AI found for you</h2>
<p class="sub">Real LinkedIn people, chosen because of what they recently posted, commented or liked. Scored 1-10 for fit and interest; only 7+ are kept.</p>
<table><tr><th>Person</th><th>Why now</th><th>AI score</th><th>Stage</th></tr>{rows or "<tr><td colspan=4>No leads yet.</td></tr>"}</table>

<h2>What the AI will say to them</h2>
<p class="sub">Written by the AI just now for these real people, in your voice. {'Not sent - test mode.' if s.dry_run else 'This is what goes out.'}</p>
<div class="grid">{sample_html}</div>

<h2>Conversations so far</h2>
<div class="grid">{convo_html}</div>

<h2>What happens next</h2>
<ol>
<li>Every morning the AI finds new people who are talking about your topic on LinkedIn.</li>
<li>Monday-Friday, 8:00-19:00 your time, it sends personal connection requests and first messages (starting slowly to protect your account).</li>
<li>When someone replies, it answers in about a minute, any time of day, in your voice.</li>
<li>No reply? It follows up on days 2, 4, 7, 10 and 14; the last message includes your checkout link.</li>
<li>Interested people get your checkout link and pay you directly. Hot leads and anyone who asks for you personally trigger an alert.</li>
<li>Every Monday you get a report: messages, replies, clicks and sales.</li>
</ol>
</div></body></html>"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Saved {out_path} - open it in a browser, or send it to the client.")
    return 0
