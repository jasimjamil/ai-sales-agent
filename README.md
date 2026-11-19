# DCL AI Closer — AI sales agent

An AI that finds buyers on LinkedIn for course creators and consultants, writes to them in the
client's own voice, replies to every response in under a minute, follows up for 14 days, sends
the client's checkout link, and reports every week. Everything shows up in **GoHighLevel (GHL)**.

```
            ┌──────────── GoHighLevel (CRM) ────────────┐
            │ sub-account per client · pipeline · tags   │
            │ onboarding form · billing · report emails  │
            └───────▲───────────────────────▲────────────┘
                    │ GHL API               │ GHL MCP
   ┌────────────────┴──────┐        ┌───────┴──────────┐
   │ This Python server    │        │ You + Claude     │
   │ jobs + webhooks       │◄──MCP──┤ Desktop (manage) │
   │ + safety limits       │        └──────────────────┘
   └───┬──────────────▲────┘
       │ Claude API   │ Unipile API + webhooks
       ▼              │
    Claude         LinkedIn
```

## What it does

| Step | Who | What happens |
|---|---|---|
| Find leads | daily job | LinkedIn searches + people who commented on topic posts → Claude scores each profile 1–10 → good ones saved and added to GHL |
| First contact | hourly job | Connection request with a personal note (or a message if already connected), inside daily limits and working hours |
| Replies | webhook | Lead writes back → Claude answers in the client's voice in ~20–55 seconds → GHL card moves (Replied → Interested → Link Sent) |
| Checkout link | AI | Sent when the lead is interested, as a tracking link (`/go/<token>`) so clicks are counted |
| Follow-ups | hourly job | Day 2, 4, 7, 10, 14 for people who never replied (the last one has the link), check-ins for people who went quiet |
| Hand-over | AI + rules | "Is this a bot?", complaints, custom requests → tagged `needs-human` in GHL, nothing sent automatically |
| Opt-out | rules | "stop", "don't message me"… → closed immediately, never contacted again |
| Weekly report | Monday job | Messages, replies, clicks, hot leads, sales → email to the client |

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
  linkedin.py   Unipile API (LinkedIn)
  crm.py        GoHighLevel API
  engine.py     the agent's work: find, contact, reply, follow up, report
  jobs.py       schedule (every 5 min / hourly / daily / Monday)
  api.py        web server: webhooks, tracking link, admin API
  cli.py        command line tool for DCL
mcp_server/server.py   MCP tools for managing everything from Claude Desktop
scripts/demo.py        full walkthrough in test mode
examples/              example client settings
docs/                  setup guide, architecture, Claude Desktop config
tests/                 automated tests
```

## Next steps

Read **[docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md)**: accounts, GHL setup, connecting
LinkedIn, deploying to Railway, Claude Desktop, and the go-live checklist.

## Important

- LinkedIn does not allow automation. Accounts that send too much can be restricted. The default limits
  (20 connection requests, 50 cold messages per day per account) are deliberately conservative.
- Start with `DRY_RUN=true`. Go live on your own LinkedIn account first at low limits for a week.
