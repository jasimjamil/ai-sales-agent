# How it works

## The parts

| Part | Role |
|---|---|
| **Claude API** | The brain: scores leads, writes openers/follow-ups/replies in the client's voice, decides when to send the link or hand over to a human. All calls are in `closer/brain.py` and return validated JSON (structured outputs). |
| **Unipile** | LinkedIn access: search, connection requests, messages, webhooks for new messages and accepted invites (`closer/linkedin.py`). |
| **GoHighLevel** | CRM: one sub-account per client, pipeline cards, notes, tags, notifications, forms, billing. Also the **Instagram and email channel**: GHL receives those messages, our server answers through GHL Conversations (`closer/crm.py`). |
| **This server** | The agent: scheduled jobs + webhooks + safety rules + database (`closer/engine.py`, `jobs.py`, `api.py`). |

## Why "workflow + AI" and not a free-roaming agent
The code decides **when** things happen (schedule, limits, follow-up days, opt-outs). Claude decides
**what to say** and **what the lead wants**. This keeps LinkedIn limits impossible to break, keeps costs
predictable, and makes every step testable.

## A lead's journey

```
find_leads (daily)          sources: topic posts (authors, commenters, likers) → client's picked posts
   │                         → saved Sales Navigator/LinkedIn searches → keyword search (next page daily)
   │                         → filter recruiters/job seekers/competitors → read full profiles of the best
   │                         → Claude scores fit + interest + writes a personal angle
   │ score ≥ 7                → GHL contact (note: why now + angle) + card in "New Lead"
   ▼
send_outreach (hourly)      connected?  yes → chat opener          → "Contacted"
   │                                    no  → invite with note       → "Contacted" (status invited)
   ▼                                          accepted (webhook)     → follow-ups continue in chat
run_followups (hourly)      day 2,4,7,10,14 if no reply; last one has the checkout link
   │                         invite not accepted in 21 days / no reply after day 17 → "Lost"
   ▼
handle_inbound (webhook)    lead replied → saved → "Replied"
   │                         "stop"/"don't message me" → "Lost" (opted out), nothing sent
   ▼
respond_to_lead (~20-55s)   Claude: intent + reply + send link? + needs human?
                              interested + link → "Link Sent" (+ hot-lead tag)
                              asked if AI / complaint / unsure → tag needs-human, nothing sent
                              not interested → "Lost"
/go/<token>                 click counted → redirect to the client's checkout
GHL "Won"                   sale recorded (workflow webhook)
weekly_report (Monday)      stats + short Claude summary → email
```

## Other flows
- **Day-1 Buyer List ($47):** `build_buyer_list` runs lead finding in rounds (ignoring the daily backlog limit)
  until ~300 qualified leads exist, mostly commenters on topic posts and on posts by the creators the client named.
- **Instagram / email:** GHL "Customer replied" workflow → `/webhooks/ghl?event=inbound&channel=...` →
  same Claude brain (channel-aware length/tone) → reply sent through GHL Conversations.
- **Onboarding:** GHL setup form → `/webhooks/ghl?event=onboard` → client created (matched by their contact in
  DCL's account) → personal `/connect/<token>` link → Unipile LinkedIn login → account saved automatically.
- **Guarantee:** the 30 days start at the first `activate`; stats show first-30-day sales and whether next month is free.

## Safety rules (closer/safety.py)
- Per LinkedIn account per day: 20 invites, 50 cold messages, 150 replies (configurable).
- Cold outreach only Mon–Fri 08:00–19:00 in the client's timezone; replies to people who wrote first go out 24/7
  (`REPLY_24_7=false` holds them during 23:00–07:00).
- Human-like delays: 20–55 s before replies, 45–180 s between cold sends.
- Only leads the AI contacted are answered — the client's normal LinkedIn inbox is never touched.
- If the client types a message to a lead themselves, the AI pauses for that lead.
- Duplicate webhooks are ignored; if two messages arrive quickly, one combined answer is sent.
- Messages from leads are treated as data in prompts (prompt-injection guard).

## Data (closer/models.py)
`Client` (offer, voice, checkout link, LinkedIn + GHL connection) → many `Lead`s (profile, score, status,
follow-up step, GHL ids, tracking token) → many `Message`s (in/out/invite/click). `Report` keeps weekly stats.
