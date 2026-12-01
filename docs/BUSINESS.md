# DCL AI Closer — the business

This is the business the code in this repository serves. Sources: the client's plan
("DCL AI Closer – $30k plan" PDF) and the sales page / checkout / setup form designs.

## One line
AI that finds buyers and closes sales for course creators and consultants. **No calls. No ads. No staff.**

## The problem we solve
Course creators and consultants have a good offer but not enough buyers. Finding people, writing to them and
following up takes hours every day. Leads go cold (someone asks at 11 pm, gets an answer the next day), nobody
follows up on every "maybe", and creators are stuck in their inbox instead of making content.

## What the client gets (the promise)
| Promise | Detail |
|---|---|
| **Finds buyers** | People on LinkedIn who *just showed interest* in the client's topic (posts, comments, likes). Works from 0 contacts. |
| **Writes to them in the client's voice** | Short, human messages trained on the client's own posts and offer. |
| **Replies in 60 seconds, 24/7** | Every reply answered within a minute, any hour. |
| **Follows up for 14 days** | Then sends the client's own checkout link. The buyer pays the client directly. |
| **Channels** | LinkedIn (main), Instagram and email. |
| **CRM** | Every lead and sale in one place (GoHighLevel). |
| **Weekly report** | Messages sent, replies, sales. |
| **Setup** | One form. Live within 24 hours. |
| **Safety** | Inside safe daily LinkedIn limits, like a person would. |

## Dream clients (ICP)
| Who | Why they fit |
|---|---|
| **Course creators** teaching skills (e.g. AI skills) to professionals | Programs of **$300+**, sell on LinkedIn |
| **Consultants and coaches** | High-value services to professionals and business owners; one sale pays for a year of the service |

The sales page focuses on: **creators who teach AI skills to professionals, managers or teams.**

## Pricing
| Plan | Price | Notes |
|---|---|---|
| Founding | **$147/month** | First 10 clients only, price locked for life (lost on cancel) |
| Standard | **$297/month** | From client 11 |
| Yearly | **$1,497/year** | Includes done-for-you setup (DCL writes replies, follow-ups, offer). Saves $267 |
| Day-1 Buyer List | **$47 one time** (order bump) | ~300 professionals who just commented on AI posts by creators like the client; the AI messages them from day 1 |

**Guarantee:** no sale from the AI Closer in the first month = next month free. No contracts, cancel anytime.

## Customer journey
1. **Sales page** (dclgo.com): problem → how it works (3 steps) → what you get → who it's for → pricing → FAQ.
2. **Checkout:** name, email, plan (monthly / yearly), $47 Buyer List bump, card (Stripe).
3. **"You're in" setup form:** program name, program page link, price, what it teaches, who it's for (job titles),
   3–5 creators or topics their buyers follow, checkout link, 3 of their own posts/DMs, Instagram handle,
   **Connect LinkedIn** button.
4. **Live within 24 hours** → AI works every day → weekly report → client stays.

## How DCL gets its own clients
- **LinkedIn (main):** the same AI finds course creators and consultants daily and messages them (DCL is client #1
  of its own system).
- **Instagram:** 3 posts per week; anyone who comments gets the demo automatically (GHL automation).
- **Referrals (from client 11):** $100 per new paying client, paid after that client's second payment.

## Growth plan to $30k/month
- 106 active clients ≈ $30k/month (10 × $147 + 96 × $297).
- Plans for **8% monthly churn**, so 15–17 new clients/month are needed at the end.
- Projection: Dec 2026: 12 clients ($2,064/mo) → Mar 2027: 37 ($9,489) → Jun 2027: 66 ($18,102) →
  **Nov 2027: 111 clients, $31,467/mo** → Dec 2027: ~$33.8k.
- Upside not counted: yearly plans, the $47 Buyer List, referrals.

**What keeps churn low:** clients must *see results* (replies, hot leads, sales) in GHL and in the weekly report,
and the guarantee must be honoured exactly.

## How each promise maps to the system
| Promise | Where in the code |
|---|---|
| Finds people who just showed interest | `engine._collect_candidates` (topic posts, creators' posts, picked posts, saved searches, keywords) |
| Client's voice | `prompts.py` + client `voice_samples`, `offer`, `extra_rules` |
| 60-second replies, 24/7 | Unipile webhook → `engine.handle_inbound` → `respond_to_lead` (20–55 s, `REPLY_24_7`) |
| Instagram + email | GHL "Customer replied" workflows → `handle_ghl_inbound` → reply via GHL Conversations |
| 14-day follow-up + checkout link | `engine.run_followups` (days 2/4/7/10/14, last one has the tracking link) |
| CRM | `crm.py` (contacts, notes, tags, pipeline `DCL AI Closer`) |
| Weekly report | `engine.weekly_report` (Monday) |
| Safe limits | `safety.py` |
| Setup form, Connect LinkedIn | `api.py` `/webhooks/ghl?event=onboard`, `/connect/<token>` |
| Day-1 Buyer List | `engine.build_buyer_list` |
| Guarantee | `client_stats()["first_month_guarantee"]`, `closer.cli guarantee` |

## Part 1 for DCL itself: the fixed outreach script (client brief "Part 1 - AI Outreach on my LinkedIn")
DCL sells AI Closer from its founder's own LinkedIn with a fixed script (`Client.flow = "script"`,
`closer/script.py`, settings in `examples/dcl_script_update.json`):
- Lead Finder: course creators, coaches, consultants selling to professionals, offer $300+ or no price shown.
  Skip fitness, ASMR, hobby, beauty, AI automation builders, very big names, anyone already contacted.
- Script (client's message order, Dec 2026, texts in `closer/script.py`): note (day 1, max 200 chars, no video)
  -> A (accepted, no reply after 2 days, no video) -> B (they answered: one line about their answer + "the catch is
  it only grows as fast as your current students/clients talk" + offer + "can I send a 50-sec video?") -> C (yes to
  video: video + text for their program, "works alongside your <what they use now>", 10 spots $147/month locked for
  life, "want me to hold one for you?") -> D (no reply 3 days after the video, once: "did you get a chance to watch
  it?"). Course creators = "students" + "course creators"; coaches/consultants = "clients" + "coaches"; never both.
- YES (hold a spot / want it / price question) -> bot stops for that person, tag `yes`, owner alerted at once
  (WhatsApp + email); the founder closes personally. NO / STOP -> "Thank you, {Name}. All the best!", then never
  again, tag `no`. Other questions -> short answer, back to the step.
  Never any payment link.
- Max 20 invites/day and 100/week, 50 messages/day. GHL tags: invited, accepted, answered, video-sent, yes, no.
  Daily report at 20:00 Bucharest: invites, accepted, answered, videos, YES, NO.
- Payment, checkout and funnel are Part 2 (later). Other clients keep the "sales" flow until they ask for a script.

## Risks to be honest about with clients
- LinkedIn does not allow automation; any tool doing outreach risks account restrictions. Mitigated with low daily
  caps, working hours and human-like delays. Sales Navigator / Premium recommended.
- Sales are confirmed by the client (buyers pay the client directly); the system counts checkout-link clicks.
- The AI hands over to the client when someone asks if it's a bot, complains, or asks for something custom.
