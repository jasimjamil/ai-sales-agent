# DCL AI Closer — AI sales agent

An AI that finds buyers on LinkedIn for course creators and consultants, writes to them in the
client's own voice, replies to every response in under a minute, follows up for 14 days, sends
the client's checkout link, and reports every week. Everything shows up in **GoHighLevel (GHL)**.

```
        ┌──────────────── GoHighLevel (CRM) ────────────────┐
        │ sub-account per client · pipeline · notes · tags  │
        │ onboarding form · billing · notifications         │
        └───────────────▲──────────────────┬────────────────┘
               GHL API  │                  │ GHL workflow webhooks
                        │                  ▼ (won, pause, onboard...)
             ┌──────────┴───────────────────────────┐
             │  This Python server (the agent)      │
             │  jobs · webhooks · safety limits     │
             └─────┬───────────────────────▲────────┘
       Claude API  │                       │ Unipile API + webhooks
                   ▼                       │
                Claude                  LinkedIn
```

## What it does

| Step | Who | What happens |
|---|---|---|
| Find leads | daily job | 4 sources (below) → cheap filters → full profiles of top candidates → Claude scores fit + interest → good ones saved and added to GHL with the reason and a personal angle |
| First contact | hourly job | Connection request with a personal note (or a message if already connected), based on what the person posted/commented, inside daily limits and working hours |
| Replies (24/7) | webhook | Lead writes back on **LinkedIn, Instagram, Facebook Messenger or email** → Claude answers in the client's voice in ~20–55 seconds, any hour → GHL card moves (Replied → Interested → Link Sent). Instagram and email go through GHL. |
| Day-1 Buyer List ($47) | after activation | ~300 qualified leads (people who just commented on topic posts and on posts by creators the client named), ready on day 1, tagged in GHL |
| Checkout link | AI | Sent when the lead is interested, as a tracking link (`/go/<token>`) so clicks are counted |
| Follow-ups | hourly job | Day 2, 4, 7, 10, 14 for people who never replied (the last one has the link), check-ins for people who went quiet |
| Hand-over | AI + rules | "Is this a bot?", complaints, custom requests → tagged `needs-human` in GHL, nothing sent automatically |
| Opt-out | rules | "stop", "don't message me"… → closed immediately, never contacted again |
| Quality guard | code | Every AI message is checked before sending; bad drafts are rewritten or handed to the client |
| Account safety | code | 4-week LinkedIn warm-up, daily caps, working hours; disconnected accounts pause and trigger a reconnect email + alert |
| Weekly report | Monday job | Messages, replies, clicks, hot leads, sales, reply rate per lead source and channel, first-month guarantee status → email to the client |
| Onboarding | GHL form | The "You're in" setup form creates the client and sends their personal **Connect LinkedIn** link |

## How it finds leads (strongest signal first)

1. **People talking about the topic now** — searches recent LinkedIn posts for the client's keywords and collects the authors, commenters and likers. Their comment is saved and used in the first message.
2. **Creators the client's buyers follow** (from the setup form) — commenters and likers on their recent posts.
3. **Specific posts** the client picks (e.g. a popular post in their niche) — commenters and likers.
4. **Saved LinkedIn / Sales Navigator searches** — paste a search URL with filters (title, industry, location…).
5. **Keyword people search.**

Searches continue page by page each day, so new people come in daily. Recruiters, job seekers, students
and the client's competitors are filtered out before any AI cost. Searching pauses automatically when
enough good leads are already waiting.

## Try it in 1 minute (no accounts needed)

```bash
pip install -r requirements.txt
python scripts/demo.py
```

The demo runs the whole flow for an example client in test mode: nothing is sent anywhere.

## Run the tests

```bash
python -m pytest -q
```

## Project layout

```
closer/
  config.py     all settings (from .env)
  models.py     database tables: Client, Lead, Message, Report
  safety.py     LinkedIn limits, working hours, opt-out rules (enforced in code)
  prompts.py    instructions for Claude - edit to change how the AI sells
  brain.py      every Claude call (structured outputs) + FakeBrain for testing
  linkedin.py   Unipile API (LinkedIn): lead sources + messaging
  crm.py        GoHighLevel API
  engine.py     the agent's work: find, contact, reply, follow up, report
  jobs.py       schedule (every 5 min / hourly / daily / Monday)
  api.py        web server: webhooks, tracking link, admin API
  quality.py    checks every AI message before it is sent
  alerts.py     emails DCL / the client about problems (deduplicated)
  cli.py        command line tool for DCL (status, preview, add-client, ...)
migrations/            database migrations (run automatically on start)
scripts/demo.py        full walkthrough in test mode
examples/              example client settings
docs/                  setup guide and architecture
tests/                 automated tests
```

## Next steps

Read **[docs/BUSINESS.md](docs/BUSINESS.md)** for the business behind this, then **[docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md)**: accounts, GHL setup, connecting
LinkedIn, deploying to Railway, and the go-live checklist.

## Important

- LinkedIn does not allow automation. Accounts that send too much can be restricted. The default limits
  (20 connection requests, 50 cold messages per day per account) are deliberately conservative.
- Start with `DRY_RUN=true`. Go live on your own LinkedIn account first at low limits for a week.
