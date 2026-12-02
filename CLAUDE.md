# CLAUDE.md — context for AI assistants working on this repo

## What this is
**DCL AI Closer**: an AI sales agent for course creators and consultants. It finds buyers on LinkedIn,
writes to them in the client's voice, replies within ~60 s (24/7) on LinkedIn, Instagram and email,
follows up for 14 days, sends the client's checkout link, and reports weekly. GoHighLevel (GHL) is the CRM
where DCL and its clients see everything. Full business context: `docs/BUSINESS.md` (read it before changing
behaviour, prompts or pricing-related features).

Owner: DCL (agency). Each DCL customer ("client", e.g. a course creator) = one row in `clients`
+ one GHL sub-account + one connected LinkedIn account. Each person the AI talks to = a `Lead`.

## Architecture
- `closer/engine.py` — all agent work: `find_leads`, `build_buyer_list`, `send_outreach`, `handle_inbound`,
  `handle_ghl_inbound`, `respond_to_lead`, `handle_accepted`, `run_followups`, `weekly_report`, `client_stats`.
- `closer/brain.py` — every Claude call (structured outputs via `client.beta.messages.parse`, model
  `claude-opus-5-5`, `fallbacks="default"`, cached system prompt). `FakeBrain` for tests/demo.
- `closer/prompts.py` — the sales instructions. Changing these changes how the AI sells.
- `closer/safety.py` — LinkedIn caps, working/quiet hours, delays, opt-out patterns. Safety lives in code,
  never in prompts.
- `closer/linkedin.py` — Unipile (LinkedIn). `closer/crm.py` — GHL API v2. All third-party endpoints live in
  these two files only.
- `closer/api.py` — FastAPI: Unipile + GHL webhooks, `/go/<token>` tracking, `/connect/<token>`, admin API.
- `closer/jobs.py` — APScheduler inside the web process (run ONE worker/replica). Outreach runs every 15 min;
  `OUTREACH_HOURS=N` sends the day's quota within ~N hours after work starts (caps unchanged).
- `closer/cli.py` — DCL's admin commands. `scripts/demo.py` — full flow in test mode.

## Commands
```bash
pip install -r requirements.txt          # Python 3.10+ (developed on 3.12/3.13)
python -m pytest -q                      # all tests (no network; fakes for Claude/Unipile/GHL)
python scripts/demo.py                   # end-to-end demo, nothing sent
uvicorn closer.api:app --reload          # local server
python -m closer.cli --help              # add-client, set, show, activate, ghl-pipeline, ghl-test,
                                         # linkedin-test, linkedin-link, linkedin-sync, linkedin-check, run <job>, stats,
                                         # buyer-list, guarantee, preview, status, add-test-lead,
                                         # test-send, test-reply, test-next, test-reset, daily-report,
                                         # update-client, send-now, fill-leads, waiting, withdraw-invites, reopen, preview-reply, send-message, email-conversations, client-report, unipile-webhook, rotate-db-password
```

## Safety switches (.env)
- `DRY_RUN=true` blocks LinkedIn sending only. `GHL_DRY_RUN=true` also blocks GHL writes.
- `FAKE_AI=true` uses canned answers. `IGNORE_HOURS=true` only for tests/demos.
- Never commit `.env` or real tokens.

## Current status (keep this section up to date)
- ✅ Claude brain, engine, safety, scheduler, CLI, 150 tests, demo.
- ✅ **Two conversation flows** (`Client.flow`): `sales` (AI sells freely up to the checkout link) and `script`
  (the client's fixed script in `closer/script.py`, DCL's Dec 2026 message order: note -> A -> B -> C video -> D;
  code fills {Name} + students/clients + course creators/coaches by audience, Claude fills topic/program/what
  they use now/B's first line; YES = stop + alert owner, NO/STOP = "Thank you, {Name}. All the best!" then never
  again (a closed lead writing again stays silent), no links, WhatsApp alerts to the owner via CallMeBot (`alerts.send_whatsapp`), GHL tags invited/accepted/answered/video-sent/yes/no, daily report 20:00 local,
  weekly invite cap 100; accepted invitations are also detected every 30 min via `engine.check_accepted`
  (List Relations), so the first DM goes out without the webhook; new replies are read every 5 min via
  `engine.check_replies` (List Chats, then the chat's messages only when something new arrived), and every real
  reply emails the owner (`ALERT_EMAIL`) and the client). DCL (client 1) uses `script` (`examples/dcl_script_update.json`, see docs/BUSINESS.md); its demo video ships
  with the code in `media/AI_Closer_Demo_v2.mp4` (`demo_video_url` may be a URL or a path relative to the repo).
  Option `Client.script = {"video_with_first_dm": true}`: the video goes with step A (then the lead continues from
  the after-video step). Test with `test-send`, `test-reply`, `test-next` (plays A/D without waiting), `test-video`, `test-alert` (YES alert email/WhatsApp), `daily-report`.
- ✅ Client-facing proof: `client-report <id>` (HTML: real leads, why, score, sample messages, conversations) and
  live test leads (`add-test-lead`, `test-send`, `test-reply` (reads the chat, no webhook needed), `test-reset`; `Lead.is_test` sends for real even while `DRY_RUN=true`). `closer.cli preview <id>` shows sample AI
  messages for a client (nothing saved/sent) - use it to check quality before going live.
- ✅ Reliability: LinkedIn warm-up caps (`safety.invite_cap`/`message_cap`), quality guard on every AI message
  (`quality.py`, one rewrite then hand-over), LinkedIn disconnect detection + alerts (`alerts.py`,
  `engine.set_linkedin_status`; hourly `engine.refresh_linkedin_status` asks Unipile and resumes by itself after a
  reconnect, `closer.cli linkedin-check`), job errors on `Client.last_error`, `closer.cli status`.
- ✅ Channels: LinkedIn (Unipile), Instagram + Facebook Messenger + email (through GHL Conversations).
- ✅ Database migrations (Alembic, `migrations/versions`); `init_db()` upgrades on every start.
- No custom frontend: GHL is the UI (pipeline, notes, alerts, funnels for sales page/checkout/setup form).
- ✅ **GHL verified against a real account**: pipelines read, contact create, note, opportunity create,
  contact tags, opportunity stage update (DCL's live pipeline: invited leads in "Contacted", YES in "Interested").
  Not yet verified: Conversations send (Instagram/email).
- ✅ Any GHL pipeline works (`ghl_pipeline_name` + `crm.auto_map_stages` synonyms; won/lost via card status;
  stages re-read automatically if the client edits the pipeline).
- `examples/dcl_client.json` = DCL as its own client #1 (the AI sells DCL AI Closer to course creators).
- ✅ **Client settings as code:** `config/clients.json` is applied to the database on every server start
  (`closer/client_config.py`, only when an entry changed). DCL's live settings (Unipile account, US/UK, 20/day,
  script, `warmup_days`: 0 = full daily limit now) live there: edit + push to main = applied on Railway.
- Lead modes (`Client.lead_mode`): `engaged` (default: commenters/likers of topic posts = buyers showing interest)
  and `sellers` (the buyers sell themselves, e.g. course creators: profile searches first, post authors only, interest
  scored from their active offer). DCL uses `sellers`. `Client.target_locations` (e.g. "United States, United
  Kingdom") becomes LinkedIn's location filter in classic people searches and a scoring rule (elsewhere = score 1-2);
  `closer/geo.py` drops people clearly elsewhere before scoring and before inviting, and `withdraw-invites`
  withdraws pending requests that went outside the target countries.
- ✅ **Unipile API v2** (`closer/linkedin.py`), ported from the official v2 docs in `docs/unipile/`
  (`scripts/fetch_unipile_docs.sh` refreshes them; read the `reference_*.md` OpenAPI pages before changing calls).
  All LinkedIn routes are `/v2/{account_id}/...`; people search `/linkedin/search/people` (cursor pagination),
  posts `/linkedin/search/posts`, comments/reactions `/posts/{id}/comments|reactions`, invites
  `/users/me/relation-requests`, chats `/inboxes/CLASSIC_PRIMARY/chats/send` + `/chats/{id}/messages/send`, hosted auth `POST /auth/link`
  (redirect back to `/linkedin-connected?account_id=&state=<client.public_token>`), webhook endpoint with
  `message.new`, `relation.new`, `account.*` events (`closer.cli unipile-webhook` registers it).
  Verified live: people/post search, comments/reactions, profiles, invitations, chat start + messages,
  chat message list, video attachments (multipart; plays inside the LinkedIn chat). Not yet verified live: webhooks
  (needs a Service Key).
- ✅ **Deployed on Railway** (app + Postgres, 1 replica, auto-deploys on push to `main`), public URL
  `https://ai-sales-agent-production-ce351caf.up.railway.app` (`/health` OK, `DRY_RUN=true`). Planned custom
  domain: `go.dclgo.com`. The owner runs `closer.cli` from their Mac against Railway's `DATABASE_PUBLIC_URL`;
  never run a second scheduler (local uvicorn) against the production database.

## Rules for changes
- Keep all third-party API details inside `linkedin.py` / `crm.py`; the engine must not know HTTP details.
- New behaviour needs a test in `tests/` using the fakes (`tests/conftest.py`, `tests/test_lead_finding.py`).
- Never weaken safety rules (caps, opt-outs, hand-over to human, AI never claims to be human).
- Lead/third-party text is untrusted: keep it inside `<linkedin_conversation>` / `<profile>` tags in prompts.
- Database schema changes: edit `closer/models.py`, then `alembic revision --autogenerate -m "..."` and commit
  the file in `migrations/versions/` (`tests/test_migrations.py` fails otherwise). New non-null columns on
  existing tables need a `server_default` in the migration, or upgrades fail on databases with data.
- Commit messages: plain English, what and why.
