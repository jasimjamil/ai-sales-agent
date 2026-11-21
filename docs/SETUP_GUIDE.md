# Setup guide — from zero to live

Follow the steps in order. Keep `DRY_RUN=true` until step 9 (it blocks LinkedIn sending; GHL still updates,
so you can see real leads arrive in GHL safely. Set `GHL_DRY_RUN=true` to block GHL too).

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
   | **Customer replied** → channel **Instagram** | `YOUR_URL/webhooks/ghl?event=inbound&channel=instagram&secret=YOUR_WEBHOOK_SECRET` |
   | **Customer replied** → channel **Email** | `YOUR_URL/webhooks/ghl?event=inbound&channel=email&secret=YOUR_WEBHOOK_SECRET` |
   | **Customer replied** → channel **Facebook** | `YOUR_URL/webhooks/ghl?event=inbound&channel=facebook&secret=YOUR_WEBHOOK_SECRET` |

   For the **Customer replied** workflows, add in the webhook's **Custom Data**:
   `message` = the message body field (`{{message.body}}`). This is how the AI Closer answers on
   **Instagram, Facebook Messenger and email**: GHL receives the message, sends it to the server, Claude writes the reply in the
   client's voice, and the server sends it back through GHL on the same channel (usually within a minute).
   Instagram and email must be connected in the client's sub-account (Settings → Integrations).
   Instagram and Facebook only allow business replies within 24 hours of the person's last message, so the AI
   doesn't send check-ins there, and a late reply goes to the client (tag `needs-human`) instead.

4. Save it as a **Snapshot** (Settings → Snapshots). Every new client gets this snapshot, so the setup
   is done in a few clicks.

### 3b. Checkout + setup form (in DCL's own sub-account)
**Step-by-step build guide with a copy-paste sales page: [funnel/GHL_FUNNEL_GUIDE.md](funnel/GHL_FUNNEL_GUIDE.md).**

These match the sales page: **checkout** (plans + $47 Day-1 Buyer List bump) → **"You're in" setup form**.

1. **Checkout:** GHL order form / payment for $147/month (founding), $297/month, $1,497/year, with the
   **$47 Day-1 Buyer List** as an order bump. (GHL **SaaS mode** can bill sub-accounts automatically.)
2. **Setup form** with these fields: Full name, Email, Program name, Link to your program page, Program price,
   What does your program teach?, Who is it for? (job titles), 3–5 creators or topics your buyers follow,
   Your checkout link, 3 of your own posts or DMs, Instagram handle, Timezone.
3. **Workflow:** trigger *Form submitted* (setup form) → **Webhook** to
   `YOUR_URL/webhooks/ghl?event=onboard&secret=YOUR_WEBHOOK_SECRET` with **Custom Data** keys:

   | Key | Form field |
   |---|---|
   | `full_name`, `email` | Full name, Email |
   | `program_name`, `program_url`, `price` | Program name, program page link, price |
   | `teaches` | What does your program teach? |
   | `job_titles` | Who is it for? |
   | `creators_topics` | Creators or topics (LinkedIn profile URLs become **creators**, the rest become **topics**) |
   | `checkout_url` | Their checkout link |
   | `posts` | Their 3 posts / DMs (the AI learns their voice) |
   | `instagram`, `timezone` | Instagram handle, timezone (e.g. `Asia/Karachi`) |
   | `buyer_list` | `yes` if they bought the $47 Day-1 Buyer List (e.g. from a tag or product field) |

   The contact id is sent automatically, so each client is matched to their contact in your account.
4. **What happens:** the client is created (inactive), and they get their personal
   **"Connect LinkedIn" link** (`YOUR_URL/connect/<token>`): by email if `RESEND_API_KEY` is set, and as a
   note on their contact in your GHL if `DCL_GHL_TOKEN` + `DCL_GHL_LOCATION_ID` are set. You can also print it:
   `python -m closer.cli linkedin-link <id>`.
5. **Cancellation:** workflow *subscription cancelled* → Webhook to
   `YOUR_URL/webhooks/ghl?event=cancel&secret=YOUR_WEBHOOK_SECRET` → the client's AI stops.

### Using the client's own pipeline (optional)
The AI works with **any** pipeline, not only `DCL AI Closer`:
```bash
python -m closer.cli ghl-pipelines 1                                  # see all pipelines + stages
python -m closer.cli ghl-pipeline 1 --name "Marketing Pipeline"       # use that one
python -m closer.cli ghl-pipeline 1 --name "Marketing Pipeline" --map interested="Negotiation"
```
Stages are matched by meaning (e.g. Qualified → interested, Proposal Sent → link sent). Missing steps keep the
card where it is, and Won/Lost set the card's status if there is no such stage. If the client renames or
deletes a stage later, the system re-reads the pipeline automatically. A separate `DCL AI Closer` pipeline is
still recommended, so AI leads don't mix with the client's own deals and automations.

### 3c. For each new client
1. Create their sub-account from the snapshot.
2. In their sub-account: **Settings → Private Integrations → Create** a token with scopes for
   **contacts**, **opportunities** and **conversations / conversation messages** (view + edit; conversations are
   needed for Instagram and email replies). Copy the token and the **Location ID** (the part after
   `/location/` in the address bar).
3. Save both in the system (step 8), run `ghl-pipeline` and `ghl-test`, then `activate`.
   If they bought the **Day-1 Buyer List**, it is built automatically within the hour after activation
   (~300 qualified leads, tagged `day1-buyer-list` in GHL), or run `python -m closer.cli buyer-list <id>`.

> The GHL API endpoints are in `closer/crm.py`. They follow GHL API v2 (`services.leadconnectorhq.com`,
> header `Version: 2021-07-28`). Check them against the official docs before going live (see step 9).

---

## 4. Unipile (LinkedIn connection) — API v2

1. Sign up at unipile.com (paid; priced per connected account).
2. In the dashboard, in the **same workspace where accounts will be linked**, create an **API key**. Put it in
   `.env` and Railway as `UNIPILE_API_KEY`, and `UNIPILE_DSN=https://api.unipile.com/v2/`.
   Check: `python -m closer.cli linkedin-test`.
3. Webhook (after deploy, step 7) — one command registers it for all events we use (new messages, accepted
   invitations, account disconnected/reconnected):
   ```bash
   python -m closer.cli unipile-webhook
   ```
   Optional: put the `UNIPILE_WEBHOOK_SECRET` it prints into Railway Variables (signature check).
4. Each client's LinkedIn must be connected to Unipile:
   - **Client self-service (recommended):** send them `python -m closer.cli linkedin-link <id>`. They log in on
     Unipile's secure page; afterwards they land on `/linkedin-connected` and the account is saved automatically.
   - **DCL's own account:** Unipile dashboard → **Link Account → LinkedIn**, then
     `python -m closer.cli linkedin-sync <id>` (saves the one account not used by another client).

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
python -m closer.cli set 1 ghl_token=pit-... ghl_location_id=...

# 4. Read their pipeline stage ids from GHL:
python -m closer.cli ghl-pipeline 1

# 5. Activate and check:
python -m closer.cli activate 1
python -m closer.cli show 1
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

## 10. Get the best leads (tune lead finding)

Each client's lead finding is set in their client settings (`examples/client_example.json`, or
`PATCH /admin/clients/<id>`):

| Setting | What to put | Tip |
|---|---|---|
| `search_keywords` | 3–6 topics their buyers talk about, comma separated: `AI for managers, learning AI tools` | Used for both post search and people search. Use the words buyers use, not the course name. |
| `search_urls` | LinkedIn or Sales Navigator search URLs, one per line | Build the search in the browser with filters (job title, industry, country, company size), copy the URL. **Best precision.** Set `linkedin_search_api` to `sales_navigator` if they use Sales Navigator. |
| `topic_post_urls` | URLs of popular posts in the niche, comma separated | People who commented "I need this" are the warmest leads. |
| `exclude_keywords` | Words that mean "not a buyer": competitors, `AI consultant, AI agency` | Recruiters, job seekers and students are already excluded globally (`GLOBAL_EXCLUDE_KEYWORDS`). |
| `ideal_buyer` | 2–3 sentences: role, seniority, industry, problem, budget | Claude uses this to score fit. The more specific, the better the leads. |

How to check quality: every lead in GHL has a note with **why now** (their post/comment), the **AI score**
(fit + interest) and the **angle** used. The weekly report shows the **reply rate per source**: put more
effort into the sources that reply most.

LinkedIn limits searches too (free accounts hit a monthly "commercial use" limit). For serious volume
the client should use **Sales Navigator** (`linkedin_search_api: sales_navigator`).

## Built-in protection (nothing to set up)
- **Warm-up:** a newly connected LinkedIn account starts at 5 invites and 10 messages a day and rises evenly to
  the full limits over 4 weeks (`WARMUP_DAYS`).
- **Quality guard:** every AI message is checked before sending (no `[Name]` placeholders, wrong names, stray
  links, robotic phrases, too long, repeats). A bad draft is rewritten once; if it's still bad it is not sent
  and the lead gets the `needs-human` tag with the draft as a suggestion.
- **Alerts:** set `ALERT_EMAIL` (and `RESEND_API_KEY`) to get an email when LinkedIn disconnects or a job fails.
- **Daily check:** `python -m closer.cli status` shows every client's LinkedIn, GHL, today's numbers and errors.

## Everyday operations

| Task | How |
|---|---|
| See what's happening | `python -m closer.cli status` (all clients), GHL pipeline per client, or `stats <id>` |
| LinkedIn disconnected | The client already got the reconnect link by email; resend it with `linkedin-link <id>` |
| A lead needs a human | Client replies on LinkedIn themselves (AI pauses automatically), then removes the `needs-human` tag to let the AI continue |
| Stop the AI for one lead | Add tag `pause-ai` in GHL |
| Record a sale | Move the GHL card to **Won** |
| Change how the AI writes | Edit `closer/prompts.py`, or the client's `voice_samples` / `extra_rules` |
| Change limits / follow-up days | Railway variables (`DAILY_*_CAP`, `FOLLOWUP_DAYS`) |
| Client cancels | GHL workflow `event=cancel`, or `python -m closer.cli deactivate <id>` |
| Guarantee (no sale in first month = next month free) | `python -m closer.cli guarantee` lists who gets a free month (the 30 days start at `activate`) |
| Day-1 Buyer List | Built automatically after activation; manual: `python -m closer.cli buyer-list <id>` |
