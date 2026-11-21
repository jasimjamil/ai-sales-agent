# Build the DCL funnel in GoHighLevel

Three screens from the design: **Sales page → Checkout ($147 + $47 bump) → "You're in" setup form**.
Build everything in **DCL's own sub-account** (not a client's). Before you start, the client must have
**connected Stripe** and created the 4 products (Payments → Products):

| Product | Price | Type |
|---|---|---|
| AI Closer – Founding | $147 | Recurring, monthly |
| AI Closer – Standard | $297 | Recurring, monthly (from client 11) |
| AI Closer – Yearly | $1,497 | Recurring, yearly |
| Day-1 Buyer List | $47 | One-time |

---

## Step 1 — Create the funnel (2 min)
**Sites → Funnels → New Funnel → From blank** → name `DCL AI Closer`. Add 4 steps:

| Step | Name | Path |
|---|---|---|
| 1 | Sales page | `/` (or `/ai-closer`) |
| 2 | Checkout | `/checkout` |
| 3 | You're in – setup | `/start` |
| 4 | Done | `/done` |

Domain: **Settings** of the funnel → connect `dclgo.com` (or a subdomain) under **Settings → Domains**.

## Step 2 — Sales page (5 min, copy-paste)
1. Open step 1 → **Edit page** → add a **full-width section** → one **row** → **one column**.
2. Add the element **Custom JS/HTML** → **Open code editor**.
3. Paste the whole content of [`sales-page.html`](sales-page.html) → **Save**.
4. Optional: replace the dark "demo video" box by adding a GHL **Video** element above/below (your demo recording).
5. All buttons already link to `/checkout`. If your checkout path is different, edit the 4 `href="/checkout"`.
6. **Save → Preview** on desktop and phone.

## Step 3 — Checkout with the $47 bump (10 min)
1. Open step 2 → **Edit page** → add a headline: **"Claim your founding spot"**.
2. Add the element **Order Form (2 step)**:
   - Step 1 fields: **Full name, Email** (add **Phone** if you want SMS).
   - Step 2: payment (Stripe card).
3. Step 2 settings (top: **Products** tab of the funnel step) → **Add product**:
   - `AI Closer – Founding` ($147/month) — set as **selected by default**
   - `AI Closer – Yearly` ($1,497/year)
   - (Customer picks one — "Allow selecting one product".)
4. **Order bump** (Products tab → **Order bump** / element **Order Confirmation/Bump**):
   - Product: `Day-1 Buyer List` ($47)
   - Headline: **YES! Add the Day-1 Buyer List – $47 one-time**
   - Text: *Before your Closer goes live, the AI builds a list of 300 professionals who just commented on AI posts
     by creators like you. Your Closer starts talking to them on day 1. One sale of your program pays for it.*
5. Under the button add: *No sale from the AI Closer in your first month? Your next month is free. Live within 24 hours.*
6. Order form settings → **after payment go to: next step** (`/start`).
7. When 10 founding spots are sold: swap the $147 product for `AI Closer – Standard` ($297).

## Step 4 — "You're in" setup form (10 min)
### 4a. Create the form
**Sites → Forms → Builder → Add form** → name `DCL setup form`. Add these fields (use **custom fields** where
GHL has no standard one; the name doesn't matter, the webhook mapping below does):

| Label on the form | Type | Webhook key (Step 5) |
|---|---|---|
| Full name | Full name (standard) | `full_name` |
| Email | Email (standard) | `email` |
| Program name | Single line | `program_name` |
| Link to your program page | Website / single line | `program_url` |
| Program price (USD) | Single line | `price` |
| What does your program teach? (one sentence) | Single line | `teaches` |
| Who is it for? (job titles) | Single line | `job_titles` |
| 3–5 creators or topics your buyers follow (LinkedIn profile links or topics, comma separated) | Multi line | `creators_topics` |
| Your checkout link (where buyers pay you) | Single line | `checkout_url` |
| Paste 3 of your own posts or DMs (so the AI writes like you) | Multi line | `posts` |
| Instagram handle (optional) | Single line | `instagram` |
| Your timezone (e.g. Asia/Karachi, Europe/London) | Single line / dropdown | `timezone` |

Button text: **Start my AI Closer**. Form success: **go to `/done`**.

### 4b. Put it on the page
Open funnel step 3 (`/start`) → headline **"You're in. 5 minutes and your Closer goes live."** → text *Answer these
once. The AI uses them to find your buyers, build your Day-1 Buyer List and write like you.* → add the **Form**
element → choose `DCL setup form`.

### 4c. Done page
Step 4 (`/done`): **"Thank you! Check your email in a few minutes: we'll send your personal 'Connect LinkedIn'
link. Your AI Closer goes live within 24 hours."**

## Step 5 — Connect the form to the AI (5 min)
**Automation → Workflows → New** → name `DCL – New client setup`:
1. Trigger: **Form Submitted** → form = `DCL setup form`.
2. Action: **Webhook** → Method **POST** → URL:
   `https://ai-sales-agent-production-ce351caf.up.railway.app/webhooks/ghl?event=onboard&secret=YOUR_WEBHOOK_SECRET`
3. **Custom Data** — add one row per key from the table in 4a (key on the left, the form field's value on the right
   via the `{{ }}` picker), plus:
   - **Day-1 Buyer List:** nothing to map. In the checkout step, add a workflow *Order Submitted → product
     "Day-1 Buyer List" → Add tag `buyer-list`*. The webhook sends the contact's tags automatically, and the
     backend builds the 300-lead list for clients with that tag.
4. **Publish.**

What happens next (automatic): the client is created in the AI system (inactive), they get the **Connect LinkedIn**
link by email (needs `RESEND_API_KEY` on Railway) and as a note on their contact (needs `DCL_GHL_TOKEN` +
`DCL_GHL_LOCATION_ID`). You can always print it: `python -m closer.cli linkedin-link <id>`.

## Step 6 — Cancellations
Workflow `DCL – Cancelled`: trigger **Subscription cancelled** (Payments) → Webhook POST to
`.../webhooks/ghl?event=cancel&secret=YOUR_WEBHOOK_SECRET` → the client's AI stops.

## Step 7 — Test the whole funnel
1. Stripe **test mode** (or a 100% coupon) → buy from the sales page.
2. Fill the setup form.
3. On your Mac: `python -m closer.cli status` → the new client appears (inactive).
4. Create their sub-account from the Snapshot → `set <id> ghl_token=... ghl_location_id=...` → `ghl-pipeline <id>`
   → they connect LinkedIn with their link → `activate <id>`.
