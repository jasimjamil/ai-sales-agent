# How we built an AI sales agent on LinkedIn (with Claude) — a teaching guide

This guide explains, from zero, how the "AI Closer" was built and set up: the tools, the accounts, the order of the
steps, how we used Claude to write the code, and the problems we hit on the way (so you can avoid them).
No programming background is needed to follow it; you will copy commands and paste results back to Claude.

---

## 1. What the agent does

An AI sales assistant that works on a LinkedIn account 24/7:

1. **Finds** the right people on LinkedIn every day (e.g. course creators in the US/UK).
2. **Reads** each profile (headline, about, recent post) and lets the AI **score** the fit from 1 to 10.
3. **Sends connection requests** from the owner's LinkedIn, within safe daily limits.
4. When someone **accepts**, it sends the first message; when they **reply**, the AI answers in about a minute.
5. It follows a **fixed script** written by the owner (or sells freely), can send a **demo video**, follows up.
6. When someone says **YES**, it stops and **alerts the owner** (email / WhatsApp). When they say **NO**, it stops.
7. **Everything is saved in a CRM** (GoHighLevel): a card per person, tags, notes with every message.
8. A **daily report** with the numbers.

---

## 2. The tools we used (and why)

| Tool | What it does in this project | Cost (check current prices) |
|---|---|---|
| **Claude Code** (claude.ai/code) | The "developer": Claude wrote all the code, tests and docs, and pushed them to GitHub | Claude subscription |
| **Claude API** (Anthropic, console.anthropic.com) | The agent's "brain": scores profiles, fills the script, understands replies | Pay per use (small per message) |
| **Unipile** (unipile.com) | Safe bridge to LinkedIn: search, connection requests, messages | Monthly, per connected account |
| **LinkedIn** | The owner's own account sends everything (Premium recommended: notes on every request) | Free / Premium |
| **GoHighLevel (GHL)** | CRM where the owner sees every lead, tag, note and pipeline stage | GHL plan |
| **GitHub** | Stores the code; every change is a commit | Free |
| **Railway** (railway.app) | Runs the server 24/7 + the Postgres database; redeploys on every push | About $5–20 / month |
| **Python 3.12** | The language (FastAPI web server, SQLAlchemy database, APScheduler jobs) | Free |
| **VS Code + Mac Terminal** | To see the files and run admin commands | Free |
| Resend / CallMeBot (optional) | Email / WhatsApp alerts and daily reports | Free tiers |

**Why an API instead of "no-code" tools:** LinkedIn automation needs strict safety rules (daily limits, working hours,
pauses), a memory of every person, and AI decisions on every reply. Code gives full control; Claude writes the code.

---

## 3. How we worked with Claude Code (the method)

1. **Start with the business document.** We gave Claude the client's plan (a PDF): what the agent must do, prices,
   the message script. Claude asked questions and proposed an architecture.
2. **Connect the GitHub repo** to Claude Code. Ask: *"Write the full code and push it to main."*
3. **Claude keeps a `CLAUDE.md` file** in the repo: what the project is, the architecture, the rules, the current
   status. Every new session reads it, so Claude never "forgets" the project. Keep it up to date.
4. **Test on your own computer**, step by step. When something fails, **copy the whole terminal output and paste it to
   Claude**. Claude reads the error, fixes the code, adds a test, and pushes. You run `git pull` and try again.
5. **Test with your own LinkedIn profile first** ("test lead"): the AI messages you, you reply like a buyer, you see
   exactly what a real lead would see. Show this to the client.
6. **Every change has an automatic test** (we ended with 130+ tests). Claude runs them before every push, so new
   features don't break old ones.
7. **Never paste secrets (API keys, passwords) in the chat.** Put them only in the `.env` file and in Railway.

Example prompts that worked well:
- *"Here is the client's PDF. Explain if this AI agent is possible and the best way to build it."*
- *"Write the full code, push directly to main, I will clone it."*
- *"Here is my terminal output: [paste]. Fix it."*
- *"The client wants only US and UK leads. Make it strict and make it live."*
- *"Write a simple explanation for the client of how the system works, with a diagram, as a PDF."*

---

## 4. Setup, step by step (in this order)

### 4.1 Computer
1. Install **Python 3.12** (python.org). Old Macs have 3.9 — too old.
2. Install **git** and **GitHub CLI** (`gh auth login` lets you clone private repos).
3. Clone the repo and create a virtual environment inside it:
   ```bash
   git clone https://github.com/<you>/<repo>.git
   cd <repo>
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
   Every time you open a new terminal: `source .venv/bin/activate` (otherwise: "command not found: python").
4. Copy `.env.example` to `.env` and fill in the keys below. **`.env` is never committed.**

### 4.2 Claude API (the brain)
console.anthropic.com → API Keys → create → put it in `.env` as `ANTHROPIC_API_KEY=...` (and later in Railway).

### 4.3 GoHighLevel (the CRM)
1. In the client's GHL sub-account: **Settings → Private Integrations → create a token** (contacts, opportunities,
   conversations scopes).
2. Find the **Location ID** (Settings → Business Profile, or in the address bar after `/location/`).
3. Create (or reuse) a **pipeline** with stages like New Lead / Contacted / Replied / Interested / Won / Lost.
4. Save them for the client and link the pipeline:
   ```bash
   python -m closer.cli set 1 ghl_token=... ghl_location_id=...
   python -m closer.cli ghl-pipeline 1
   python -m closer.cli ghl-test 1
   ```

### 4.4 Unipile + LinkedIn
1. Create a Unipile account, then **connect the LinkedIn account** in the Unipile dashboard (the owner logs in with their
   own LinkedIn — we never see the password).
2. Create an **API key in the same workspace** as the LinkedIn account; put it in `.env` as `UNIPILE_API_KEY` and
   `UNIPILE_DSN=https://api.unipile.com/v2/`.
3. Link the account to the client: `python -m closer.cli linkedin-sync 1` (or `set 1 unipile_account_id=acc_...`).
4. Check: `python -m closer.cli linkedin-check 1` → "running".
5. Optional but recommended: a **Unipile Service Key** to register the webhook (instant replies):
   `python -m closer.cli unipile-webhook`.

### 4.5 Railway (24/7 server)
1. railway.app → New Project → **Deploy from GitHub repo** (give Railway access to the private repo).
2. Add a **Postgres** database to the same project.
3. In the app service → **Variables**: `ANTHROPIC_API_KEY`, `UNIPILE_API_KEY`, `UNIPILE_DSN`, `WEBHOOK_SECRET`,
   `ADMIN_API_KEY`, `PUBLIC_BASE_URL` (your Railway https address), `DATABASE_URL` (reference to Postgres),
   `DRY_RUN=true` at first (test mode), later `DRY_RUN=false`.
4. Settings → Networking → **Generate domain** → open `/health` → `{"ok": true, "database": "ok"}`.
5. Postgres → **Public networking** → copy `DATABASE_PUBLIC_URL` into your Mac `.env` as `DATABASE_URL`, so your
   admin commands work on the live database. **Never type into the Postgres variables, only copy.**
6. Keep **1 replica** (the scheduler runs inside the web server).

### 4.6 The client's settings
Who to find, the offer, the script, limits and countries live in **`config/clients.json`**. Edit it (or ask Claude),
push to GitHub, and Railway applies it on the next deploy — no laptop commands. Important fields:
`ideal_buyer`, `search_keywords`, `exclude_keywords`, `target_locations` (e.g. "United States, United Kingdom"),
`daily_invite_cap` (e.g. 20), `flow` ("script"), `lead_mode` ("sellers" when the buyers are creators themselves),
`demo_video_url`, `timezone`.

### 4.7 Test, then go live
```bash
python -m closer.cli add-test-lead 1 https://www.linkedin.com/in/<your-profile>
python -m closer.cli test-send 89        # the AI messages your own profile
python -m closer.cli test-reply 89       # reply on LinkedIn, the AI answers in ~1 minute
python -m closer.cli test-video 89       # the demo video message
python -m closer.cli client-report 1 --out report.html   # a page to show the client
```
Go live: Railway Variables `DRY_RUN=false` (and `WARMUP_DAYS=0` if the client accepts the full limit from day 1),
then `python -m closer.cli activate 1`.

---

## 5. What runs by itself every day (on Railway)

| When (client's time) | What |
|---|---|
| 3× a day | Find new people (only the target countries), AI scores them, good ones saved + GHL card |
| Mon–Fri 08:00–19:00 | Connection requests up to the daily limit, with random pauses |
| Every 30 min | Who accepted? → first message (optionally with the video) |
| Any time | Answers replies in about a minute; YES → alert; NO → stop |
| After 2 / 3 days | Follow-ups (only once each) |
| Every hour | Is LinkedIn still connected? Pauses / resumes by itself |
| 20:00 | Daily report |

---

## 6. Safety rules (protect the LinkedIn account)

- Daily and weekly limits (e.g. 20 requests/day, 100/week, 50 messages/day). Start slow on new accounts (warm-up).
- Only working hours on weekdays; random 45–180 s pauses between actions.
- After LinkedIn says "too many requests" (429), stop for the day.
- Free LinkedIn accounts get only a few connection notes per month; after that requests go without a note and the
  first message is sent when they accept. **LinkedIn Premium** = a note on every request.
- The AI never pretends to be human, never sends payment links in the script flow, stops on "no"/"stop", and hands
  the conversation to the owner on YES or anything unusual.
- A quality check reads every AI message before it is sent (right name, no placeholders, no links, no repeats).

---

## 7. Daily admin commands (cheat sheet)

```bash
python -m closer.cli status               # health: live/test, limits used, leads waiting, why fewer, last search
python -m closer.cli linkedin-check 1     # is LinkedIn connected? reconnect steps if not
python -m closer.cli waiting 1            # leads about to be contacted, with location check
python -m closer.cli fill-leads 1 --target 20    # search now until 20 good leads wait
python -m closer.cli send-now 1 --count 20       # send now (weekdays, working hours)
python -m closer.cli withdraw-invites 1 [--yes]  # withdraw requests sent outside the target countries
python -m closer.cli daily-report 1 [--send]     # today's numbers
python -m closer.cli deactivate 1 / activate 1   # pause / resume everything
```

---

## 8. Problems we hit (and the fixes) — read this before you start

| Problem | Cause | Fix |
|---|---|---|
| `command not found: python` | Virtual environment not active | `source .venv/bin/activate` |
| pip errors | Python 3.9 on the Mac | Install Python 3.12, recreate `.venv` |
| GHL "location not found" | Pasted the whole GHL address | The `set` command extracts the Location ID; or paste only the ID |
| GHL stages not found | Pipeline names differ | The code maps stage names by synonyms; `ghl-pipeline 1 --map ...` to pick by hand |
| Unipile returns no accounts | API key from a different workspace | Create the key in the same workspace as the LinkedIn account |
| `429 Too Many Requests` | Too many LinkedIn calls at once | Paced profile reads; stop searching for the day after a 429 |
| Connection note refused | Free accounts: 200 characters max and a few notes per month | Notes ≤ 200; after the limit, send without a note until next month |
| First DM failed (501) | LinkedIn chats must start from the account's main inbox | Use the `CLASSIC_PRIMARY` inbox endpoint |
| Webhook refused (403) | Unipile needs a **Service Key** for webhooks | Service Key, or add the webhook in the Unipile dashboard; meanwhile the server polls (accepted invites every 30 min) |
| Video too large (413) / "Expected array" | Files must be sent as multipart, as an array | Multipart `attachments[0]`; fallback: a link to the video |
| Wrong people (students, other countries) | Comments/likes on course posts are mostly learners | "Sellers" lead mode (profile searches first) + strict country check |
| "LinkedIn not connected" after reconnecting | Reconnecting created a **new** Unipile account ID | Point the client to the new ID (in `config/clients.json`), delete the old account |
| Commands time out / `github.com` not found | The Mac had no internet (DNS) | Fix Wi-Fi/DNS; the server keeps running anyway |
| Nothing sent | `DRY_RUN=true`, client inactive, warm-up, weekend, or few good leads | `status` shows a "Why fewer" line for each reason |
| GitHub contributions not showing | Commits made with another email | Set `git config user.email` to the email on your GitHub account |

---

## 9. Security checklist

- Keys only in `.env` (Mac) and Railway Variables. Never in the chat, never in GitHub.
- If a key was ever pasted somewhere, **rotate it** (create a new one, delete the old one).
- Keep the database password private; `python -m closer.cli rotate-db-password` helps change it.
- Give each client their own GHL sub-account and their own LinkedIn connection.

---

## 10. How to start the same project for a new client (short version)

1. New client's info: offer, price, ideal buyer, countries, script, video, timezone.
2. Their GHL sub-account token + Location ID; their pipeline.
3. They connect their LinkedIn in Unipile (or with the `/connect/<token>` link the system gives).
4. Add them: `python -m closer.cli add-client <their-json>`, then `ghl-pipeline`, `linkedin-sync`.
5. Put their settings in `config/clients.json`, push → Railway applies.
6. Test with your own profile, show them the result, then `DRY_RUN=false` and `activate`.

With Claude Code, every one of these steps can be asked in plain words: describe what you want, paste what you see,
and let Claude change the code, test it and push it.
