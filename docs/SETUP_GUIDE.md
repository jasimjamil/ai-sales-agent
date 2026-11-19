# Setup guide — from zero to live

Follow the steps in order. Keep `DRY_RUN=true` until step 9.

---

## 1. Run it on your computer (test mode)

1. Install Python 3.11 or newer (python.org).
2. Clone the repo and install:
   ```bash
   git clone https://github.com/jasimjamil/ai-sales-agent.git
   cd ai-sales-agent
   pip install -r requirements.txt
   ```
3. Run the demo (no accounts needed):
   ```bash
   python scripts/demo.py
   ```
4. Run the tests:
   ```bash
   python -m pytest -q
   ```
5. Create your settings file: copy `.env.example` to `.env`. You'll fill it in over the next steps.

---

## 2. Claude API key

1. Go to console.anthropic.com → sign up → add billing.
2. **API Keys** → Create key → put it in `.env` as `ANTHROPIC_API_KEY=...`
3. Test with real AI (still sends nothing):
   ```bash
   python scripts/demo.py --real-ai
   ```
   Read the messages it writes. If you don't like the style, edit `closer/prompts.py`
   or the client's `voice_samples` and `extra_rules`.

**Cost:** roughly 1–2 US cents per message the AI writes (model `claude-opus-5-5`).
To make it cheaper, set `CLAUDE_MODEL=claude-sonnet-5-5` in `.env`, then check the quality with the demo.

---

## 3. GoHighLevel setup (one time)

### 3a. Build the template sub-account
In your GHL agency account, create a sub-account called "DCL Template" and set up:

1. **Pipeline** (Opportunities → Pipelines → Add) named exactly **`DCL AI Closer`** with these stages,
   spelled exactly like this:
   `New Lead`, `Contacted`, `Replied`, `Interested`, `Link Sent`, `Won`, `Lost`
2. **Tags** the system uses: `linkedin-lead`, `dcl-ai-closer`, `hot-lead`, `link-sent`,
   `clicked-checkout`, `needs-human`, `opted-out`, `pause-ai`.
3. **Workflows** (Automation → Workflows). Each one ends with a **Webhook** action
   (method POST) pointing to your server. `YOUR_URL` is your Railway URL (step 7):

   | Workflow trigger | Webhook URL |
   |---|---|
   | Opportunity stage changed → stage = Won | `YOUR_URL/webhooks/ghl?event=won&secret=YOUR_WEBHOOK_SECRET` |
   | Contact tag added → `pause-ai` | `YOUR_URL/webhooks/ghl?event=pause&secret=YOUR_WEBHOOK_SECRET` |
   | Contact tag removed → `pause-ai` or `needs-human` | `YOUR_URL/webhooks/ghl?event=resume&secret=YOUR_WEBHOOK_SECRET` |
   | Contact tag added → `needs-human` | (no webhook) send the client an SMS/email/app notification: "A lead needs you" |
   | Contact tag added → `hot-lead` | (no webhook) notify the client: "Hot lead!" |

4. Save it as a **Snapshot** (Settings → Snapshots). Every new client gets this snapshot, so the setup
   is done in a few clicks.

### 3b. Onboarding form + billing (in your agency's main sub-account)
1. Create a form with these fields: Name, Email, Offer (what you sell), Price, Checkout link,
   Ideal buyer, LinkedIn search keywords (comma separated), 3 posts you wrote (voice samples),
   Timezone.
2. Workflow: *Form submitted* → **Webhook** to
   `YOUR_URL/webhooks/ghl?event=onboard&secret=YOUR_WEBHOOK_SECRET`. In the webhook's
   **Custom Data**, map the form fields to these keys: `name`, `email`, `offer`, `price`,
   `checkout_url`, `ideal_buyer`, `search_keywords`, `voice_samples`, `timezone`.
   This creates the client in the system (inactive until you finish setup).
3. Billing: use GHL **SaaS mode** (needs the higher agency plan) or a GHL payment link / Stripe for
   $147 (founding, first 10) and $297/month.

### 3c. For each new client
1. Create their sub-account from the snapshot.
2. In their sub-account: **Settings → Private Integrations → Create** a token with scopes for
   **contacts** and **opportunities** (view + edit). Copy the token and the **Location ID**
   (Settings → Business Profile).
3. Save both in the system (step 8).

> The GHL API endpoints are in `closer/crm.py`. They follow GHL API v2 (`services.leadconnectorhq.com`,
> header `Version: 2021-07-28`). Check them against the official docs before going live (see step 9).

---

## 4. Unipile (LinkedIn connection)

1. Sign up at unipile.com (paid; priced per connected account).
2. In the dashboard copy your **DSN** (like `api8.unipile.com:13851`) and create an **API key**.
   Put both in `.env` (`UNIPILE_DSN`, `UNIPILE_API_KEY`).
3. Webhooks (after deploy, step 7) — create two webhooks in the Unipile dashboard (or via API):
   - Source **messaging** (new messages) → `YOUR_URL/webhooks/unipile?secret=YOUR_WEBHOOK_SECRET`
   - Source **users** (new relations / accepted invites) → same URL
4. Each client connects their LinkedIn with a link you generate (step 8).

> The Unipile endpoints are in `closer/linkedin.py`. Check them against developer.unipile.com before
> going live (see step 9).

**LinkedIn account tips for clients:** LinkedIn Premium or Sales Navigator is recommended (free
accounts can only add a few notes to connection requests per month; if a client has a free account,
set `INVITE_WITH_NOTE=false`, then the first message is sent after they accept).

---

## 5. Email for weekly reports (optional)

1. Sign up at resend.com, verify your domain, create an API key.
2. `.env`: `RESEND_API_KEY=...` and `REPORT_FROM_EMAIL=DCL AI Closer <reports@yourdomain.com>`.
   (Or skip this and send reports from GHL.)

---

## 6. Try the server locally

```bash
uvicorn closer.api:app --reload
```
Open http://localhost:8000/health. You should see `{"ok": true, "dry_run": true, ...}`.

---

## 7. Deploy to Railway (~$5/month)

1. railway.app → sign in with GitHub → **New Project → Deploy from GitHub repo** → pick `ai-sales-agent`.
   The included `Dockerfile` and `railway.json` are picked up automatically.
2. Add a database: **New → Database → PostgreSQL**. In your app's **Variables**, add
   `DATABASE_URL` = `${{Postgres.DATABASE_URL}}`.
3. Add all other variables from your `.env` (keep `DRY_RUN=true` for now).
4. **Settings → Networking → Generate Domain**. Put that URL in `PUBLIC_BASE_URL`.
5. Open `https://YOUR_URL/health` to check it's running.
6. Keep **1 replica only** (the scheduler runs inside the server).

Free alternative: an Oracle Cloud "Always Free" VM, running the same Docker image.

---

## 8. Add your first client (start with DCL itself!)

From your computer, with `DATABASE_URL` in `.env` pointing to the Railway Postgres
(copy the public URL from Railway):

```bash
# 1. Edit examples/client_example.json with the real details, then:
python -m closer.cli add-client examples/client_example.json

# 2. Send the client this link so they connect LinkedIn
#    (needs PUBLIC_BASE_URL, UNIPILE_* and WEBHOOK_SECRET in .env):
python -m closer.cli linkedin-link 1

# 3. Save their GHL token + location id:
curl -X PATCH https://YOUR_URL/admin/clients/1 \
  -H "X-Admin-Key: YOUR_ADMIN_API_KEY" -H "Content-Type: application/json" \
  -d '{"ghl_token": "pit-...", "ghl_location_id": "..."}'

# 4. Read their pipeline stage ids from GHL:
python -m closer.cli ghl-pipeline 1

# 5. Activate:
python -m closer.cli activate 1
python -m closer.cli list-clients
```

Run a job by hand to see what happens:
```bash
python -m closer.cli run find_leads 1
python -m closer.cli stats 1
```

---

## 9. Go live (carefully)

1. **Check the API connectors** (`closer/linkedin.py` and `closer/crm.py`) against the official Unipile and
   GHL docs. They were written without access to those docs, so field names may need small changes.
   With `DRY_RUN=true`, run `find_leads` and check that real LinkedIn profiles come in.
2. Set low limits for week 1: `DAILY_INVITE_CAP=5`, `DAILY_MESSAGE_CAP=10`.
3. Set `DRY_RUN=false` **on your own LinkedIn account first** (DCL as client #1).
4. Watch for a week: GHL pipeline, the messages the AI writes, any `needs-human` tags.
5. Then raise the limits slowly (max 20 invites / 50 messages per day) and onboard founding clients.

---

## 10. Manage everything from Claude Desktop (MCP)

1. Install Claude Desktop → **Settings → Developer → Edit Config**.
2. Paste the contents of `docs/claude_desktop_config.example.json` and fill in:
   - `dcl-ai-closer`: path to `mcp_server/server.py` on your computer, and the Railway Postgres URL
   - `ghl` (optional): GHL's official MCP server with a Private Integration token + Location ID
     (needs Node.js for `npx`; check GHL's help center for the current MCP URL and headers)
3. Restart Claude Desktop. Now ask things like:
   - "Give me an overview of all clients this week"
   - "Show me hot leads for Sara"
   - "Which leads need a human?"
   - "Show the conversation with lead 42"
   - "Pause the AI for lead 42"

---

## Everyday operations

| Task | How |
|---|---|
| See what's happening | GHL pipeline per client, or ask Claude Desktop |
| A lead needs a human | Client replies on LinkedIn themselves (AI pauses automatically), then removes the `needs-human` tag to let the AI continue |
| Stop the AI for one lead | Add tag `pause-ai` in GHL |
| Record a sale | Move the GHL card to **Won** |
| Change how the AI writes | Edit `closer/prompts.py`, or the client's `voice_samples` / `extra_rules` |
| Change limits / follow-up days | Railway variables (`DAILY_*_CAP`, `FOLLOWUP_DAYS`) |
| Client cancels | GHL workflow `event=cancel`, or `python -m closer.cli deactivate <id>` |
