"""Command line tool for DCL.

    python -m closer.cli init-db
    python -m closer.cli add-client examples/client_example.json [--activate]
    python -m closer.cli list-clients
    python -m closer.cli activate 1
    python -m closer.cli ghl-pipelines 1           # list the client's GHL pipelines and their stages
    python -m closer.cli ghl-pipeline 1            # link "DCL AI Closer" (or --name "Any Pipeline")
    python -m closer.cli ghl-test 1                # create a test contact + card in GHL to prove it works
    python -m closer.cli linkedin-link 1           # link for the client to connect LinkedIn
    python -m closer.cli run find_leads 1          # run a job now
    python -m closer.cli stats 1
    python -m closer.cli show 1                    # see a client's settings (secrets hidden)
    python -m closer.cli linkedin-test             # check the Unipile address + API key work
    python -m closer.cli linkedin-link 1 --direct  # secure Unipile login link (works before deploying)
    python -m closer.cli linkedin-sync 1           # after the client connected: find + save their account
    python -m closer.cli buyer-list 1              # build the Day-1 Buyer List (300 leads) now
    python -m closer.cli preview 1 --out preview.md   # sample AI messages to check/show the client
    python -m closer.cli guarantee                 # who gets a free month (no sale in first 30 days)
    python -m closer.cli status                    # health of every client: LinkedIn, warm-up, today, errors
    python -m closer.cli rotate-db-password        # new database password (if the old one was shared)
    python -m closer.cli unipile-webhook           # register the Unipile webhook (messages, accepts, status)
    python -m closer.cli add-test-lead 1 https://www.linkedin.com/in/a-friend   # live test with a friend
    python -m closer.cli test-send 7               # AI messages that test lead now (real, even in DRY_RUN)
    python -m closer.cli test-reply 7              # watch that chat 15 min; the AI answers each reply
    python -m closer.cli test-reset 7              # delete the AI's test messages and start again
    python -m closer.cli test-next 7               # script flow: send step A or D now (no 2-3 day wait)
    python -m closer.cli test-video 7              # send the demo video message to that test lead now
    python -m closer.cli test-alert 7              # send the YES alert (email/WhatsApp) for that test lead
    python -m closer.cli send-now 1 [--count 25]   # real outreach now from the Mac (DRY_RUN must be false)
    python -m closer.cli fill-leads 1 [--target 25] # search in rounds until enough good leads wait
    python -m closer.cli withdraw-invites 1 [--yes] # withdraw requests to people outside target_locations
    python -m closer.cli waiting 1                 # good leads waiting to be contacted (location, score)
    python -m closer.cli daily-report 1 [--send]   # script flow: today's numbers
    python -m closer.cli update-client 1 examples/dcl_client.json   # apply a JSON file to an existing client
    python -m closer.cli client-report 1 --out report.html   # page to show the client what the AI does
    python -m closer.cli set 1 unipile_account_id=abc123 ghl_location_id=xyz ghl_token=pit-...
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

from .config import get_settings
from .crm import CRMError, GHLClient
from .linkedin import WEBHOOK_EVENTS, LinkedInError
from .db import OldDatabaseError, database_label, init_db, session_scope, utcnow
from .engine import Engine
from .models import Client, Lead


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(prog="closer")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db")
    a = sub.add_parser("add-client")
    a.add_argument("file")
    a.add_argument("--activate", action="store_true")
    sub.add_parser("list-clients")
    sub.add_parser("guarantee")
    sub.add_parser("status")
    sub.add_parser("rotate-db-password")
    sub.add_parser("unipile-webhook")
    atl = sub.add_parser("add-test-lead")
    atl.add_argument("client_id", type=int)
    atl.add_argument("profile", help="LinkedIn profile URL or public name of someone you know")
    sub.add_parser("test-send").add_argument("lead_id", type=int)
    trp = sub.add_parser("test-reply", help="AI answers the test lead's LinkedIn replies (no webhook needed)")
    trp.add_argument("lead_id", type=int)
    trp.add_argument("--minutes", type=int, default=15, help="how long to keep watching the chat")
    wl = sub.add_parser("waiting", help="list the good leads waiting to be contacted, with location and score")
    wl.add_argument("client_id", type=int)
    wi = sub.add_parser("withdraw-invites", help="withdraw pending requests to people outside target_locations")
    wi.add_argument("client_id", type=int)
    wi.add_argument("--yes", action="store_true", help="really withdraw (without it: only show who)")
    fl = sub.add_parser("fill-leads", help="search in rounds until enough good leads are waiting")
    fl.add_argument("client_id", type=int)
    fl.add_argument("--target", type=int, default=0, help="good leads waiting (default: today's invite limit)")
    fl.add_argument("--rounds", type=int, default=6)
    sn = sub.add_parser("send-now", help="send connection requests / first DMs for a client now (real sends)")
    sn.add_argument("client_id", type=int)
    sn.add_argument("--count", type=int, default=25, help="max requests + DMs in this run (caps still apply)")
    sub.add_parser("test-alert", help="send the YES alert (email/WhatsApp) for a test lead now"
                   ).add_argument("lead_id", type=int)
    ec = sub.add_parser("email-conversations", help="email all LinkedIn conversations so far to the owner")
    ec.add_argument("client_id", type=int)
    ec.add_argument("--days", type=int, default=0, help="only conversations active in the last N days")
    ec.add_argument("--all", action="store_true", help="also people who did not reply yet")
    ec.add_argument("--print-only", action="store_true", help="show it here, don't email")
    sm = sub.add_parser("send-message", help="send your own text to a lead on LinkedIn, exactly as written")
    sm.add_argument("lead_id", type=int)
    sm.add_argument("--text", required=True, help="the message, in quotes")
    sub.add_parser("preview-reply", help="show what the AI would answer this lead now (nothing is sent)"
                   ).add_argument("lead_id", type=int)
    sub.add_parser("reopen", help="undo a wrong 'no': the conversation continues, the AI answers their last message"
                   ).add_argument("lead_id", type=int)
    tv = sub.add_parser("test-video", help="send the demo video message (script step C) to a test lead now")
    tv.add_argument("lead_id", type=int)
    tv.add_argument("--text", default="", help="your own short message to send with the video")
    tv.add_argument("--video-only", action="store_true", help="send only the video (the message already went)")
    sub.add_parser("test-next", help="script flow: send the next timed step (A or D) to a test lead now"
                   ).add_argument("lead_id", type=int)
    dr = sub.add_parser("daily-report", help="today's numbers (script flow); --send emails it")
    dr.add_argument("client_id", type=int)
    dr.add_argument("--send", action="store_true")
    uc = sub.add_parser("update-client", help="update a client from a JSON file (same format as add-client)")
    uc.add_argument("client_id", type=int)
    uc.add_argument("file")
    sub.add_parser("test-reset", help="delete the AI's test messages and start the test again").add_argument(
        "lead_id", type=int)
    cr = sub.add_parser("client-report")
    cr.add_argument("client_id", type=int)
    cr.add_argument("--out", default="client-report.html")
    cr.add_argument("--messages", type=int, default=3, help="how many leads get sample messages")
    lt = sub.add_parser("linkedin-test")
    lt.add_argument("--raw", action="store_true", help="show Unipile's raw answer (to debug)")
    gp = sub.add_parser("ghl-pipeline")
    gp.add_argument("client_id", type=int)
    gp.add_argument("--name", help="pipeline to use (default: the saved one, or 'DCL AI Closer')")
    gp.add_argument("--map", nargs="*", help='pick stages by hand, e.g. link_sent="Proposal Sent"')
    sub.add_parser("ghl-pipelines").add_argument("client_id", type=int)
    pv = sub.add_parser("preview", help="sample messages written by the AI for this client (nothing is sent)")
    pv.add_argument("client_id", type=int)
    pv.add_argument("--count", type=int, default=1, help="how many sample leads (each takes about a minute)")
    pv.add_argument("--out", help="also save as a Markdown file to share with the client")
    for name in ("activate", "deactivate", "ghl-test", "linkedin-sync", "linkedin-check", "stats", "show",
                 "buyer-list"):
        sub.add_parser(name).add_argument("client_id", type=int)
    ll = sub.add_parser("linkedin-link")
    ll.add_argument("client_id", type=int)
    ll.add_argument("--direct", action="store_true", help="Unipile link straight away (no deployed server needed)")
    st = sub.add_parser("set")
    st.add_argument("client_id", type=int)
    st.add_argument("values", nargs="+", help="field=value pairs")
    r = sub.add_parser("run")
    r.add_argument("job", choices=["find_leads", "send_outreach", "run_followups", "check_accepted", "weekly_report"])
    r.add_argument("client_id", type=int)
    args = p.parse_args(argv)

    try:
        init_db()
    except OldDatabaseError as e:
        print(e)
        return 1
    except OperationalError as e:
        print(f"Can't reach the database ({database_label()}).\n"
              "- Check this computer's internet connection (open github.com in the browser; turn off VPN).\n"
              "- Check in Railway that the Postgres service is running and has public access.\n"
              f"Details: {str(e.orig if hasattr(e, 'orig') else e).splitlines()[0][:200]}")
        return 1
    if getattr(args, "client_id", None) is not None:
        with session_scope() as s:
            if s.get(Client, args.client_id) is None:
                ids = [str(i) for i in s.execute(select(Client.id).order_by(Client.id)).scalars()]
                print(f"Client {args.client_id} not found.")
                print("Existing clients:", ", ".join(ids) if ids else "none yet")
                print("Add one first:  python -m closer.cli add-client examples/client_example.json")
                return 1
    if args.cmd == "init-db":
        print("Database ready:", get_settings().database_url)
    elif args.cmd == "add-client":
        data = json.load(open(args.file, encoding="utf-8"))
        with session_scope() as s:
            c = Client(**data, active=args.activate)
            s.add(c)
            s.flush()
            print(f"Client created: id={c.id} name={c.name} active={c.active}")
    elif args.cmd == "list-clients":
        with session_scope() as s:
            for c in s.execute(select(Client).order_by(Client.id)).scalars():
                print(f"{c.id:>3}  {c.name:<30} active={c.active}  linkedin={'yes' if c.unipile_account_id else 'no'}"
                      f"  ghl={'yes' if c.ghl_token else 'no'}")
    elif args.cmd in ("activate", "deactivate"):
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            c.active = args.cmd == "activate"
            if c.active and c.live_since is None:
                c.live_since = utcnow()  # the 30-day guarantee starts now
            print(f"{c.name}: active={c.active}")
            if c.active:
                missing = [label for label, ok in (("LinkedIn (unipile_account_id)", c.unipile_account_id),
                                                   ("GHL token/location", c.ghl_token and c.ghl_location_id),
                                                   ("GHL pipeline (run ghl-pipeline)", c.ghl_stage_ids),
                                                   ("checkout_url", c.checkout_url)) if not ok]
                if missing:
                    print("Warning - still missing:", ", ".join(missing))
                if c.buyer_list_ordered and not c.buyer_list_done_at:
                    print("Day-1 Buyer List ordered: it will be built within the hour (or run: buyer-list",
                          f"{c.id})")
    elif args.cmd == "status":
        return _status()
    elif args.cmd == "add-test-lead":
        return _add_test_lead(args.client_id, args.profile)
    elif args.cmd == "test-send":
        result = Engine().contact_test_lead(args.lead_id)
        print(result)
        if not result.startswith("sent"):
            return 1
        print("\nNow accept the request / reply on LinkedIn with the test account. The AI answers within about a")
        print("minute, and the card moves in GHL (needs the Unipile webhook: python -m closer.cli unipile-webhook).")
    elif args.cmd == "client-report":
        from .report_html import build_client_report
        return build_client_report(args.client_id, args.out, args.messages)
    elif args.cmd == "waiting":
        from .geo import location_matches
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            rows = s.execute(select(Lead).where(Lead.client_id == c.id, Lead.status == "new", Lead.paused.is_(False))
                             .order_by(Lead.score.desc(), Lead.id)).scalars().all()
            targets = [t.strip() for t in (c.target_locations or "").split(",") if t.strip()]
            print(f"{len(rows)} good leads waiting for {c.name} (target: {c.target_locations or 'anywhere'})\n")
            for x in rows:
                ok = location_matches(x.location, targets) if targets else True
                mark = {True: "OK ", False: "OUT", None: "?  "}[ok]
                print(f"[{mark}] {x.score}/10  {x.name[:28]:<28}  {(x.location or 'location unknown')[:36]:<36}  "
                      f"{(x.headline or '')[:50]}")
            if any(location_matches(x.location, targets) is False for x in rows if targets):
                print("\nOUT = outside the target countries: they will be skipped automatically, not invited.")
    elif args.cmd == "withdraw-invites":
        for line in Engine().withdraw_off_target_invites(args.client_id, apply=args.yes):
            print(line)
        if not args.yes:
            print("\nNothing was changed. To withdraw these requests run the same command with --yes")
    elif args.cmd == "fill-leads":
        r = Engine().fill_leads(args.client_id, target=args.target or None, max_rounds=args.rounds)
        print(r)
        print(f"\n{r.get('waiting', 0)} good leads waiting to be contacted."
              + (f" Stopped: {r['stopped']}." if r.get("stopped") else ""))
    elif args.cmd == "send-now":
        return _send_now(args.client_id, args.count)
    elif args.cmd == "test-alert":
        result = Engine().send_test_alert(args.lead_id)
        print(result)
        return 0 if result.startswith("sent") else 1
    elif args.cmd == "email-conversations":
        from . import alerts

        text, n = Engine().conversations_digest(args.client_id, days=args.days or None, everyone=args.all)
        print(text)
        if args.print_only:
            return 0
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            to = []
            for e in (get_settings().alert_email, c.email if c else ""):  # ALERT_EMAIL first, each address once
                if e and e.strip() and e.strip().lower() not in [x.lower() for x in to]:
                    to.append(e.strip())
        if not to:
            print("\nNot emailed: set ALERT_EMAIL in .env (and python -m closer.cli set 1 email=...).")
            return 1
        ok = all([alerts.send_email([addr], f"AI Closer - {n} LinkedIn conversation(s)", text) for addr in to])
        print(f"\n{'Emailed to ' + ', '.join(to) if ok else 'NOT emailed - check RESEND_API_KEY and REPORT_FROM_EMAIL in .env'}")
        return 0 if ok else 1
    elif args.cmd == "send-message":
        result = Engine().send_own_message(args.lead_id, args.text)
        print(result)
        return 0 if result.startswith("sent") else 1
    elif args.cmd == "preview-reply":
        print(Engine().preview_reply(args.lead_id))
    elif args.cmd == "reopen":
        print(Engine().reopen_lead(args.lead_id))
    elif args.cmd == "test-video":
        result = Engine().send_test_video(args.lead_id, text=args.text, video_only=args.video_only)
        print(result)
        return 0 if result.startswith("sent") else 1
    elif args.cmd == "test-next":
        result = Engine().script_next_now(args.lead_id)
        print(result)
        return 0 if result.startswith("sent") else 1
    elif args.cmd == "daily-report":
        print(Engine().daily_report(args.client_id, send=args.send))
    elif args.cmd == "update-client":
        data = json.load(open(args.file, encoding="utf-8"))
        editable = {c.name for c in Client.__table__.columns} - {"id", "created_at", "public_token"}
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            if not c:
                print("Client not found")
                return 1
            for field, value in data.items():
                if field in editable:
                    setattr(c, field, value)
                else:
                    print(f"Skipped unknown field '{field}'")
            print(f"{c.name}: updated {', '.join(k for k in data if k in editable)}")
    elif args.cmd == "test-reset":
        for line in Engine().reset_test_lead(args.lead_id):
            print(line)
        print(f"\nNow:  python -m closer.cli test-send {args.lead_id}   then   python -m closer.cli test-reply {args.lead_id}")
    elif args.cmd == "test-reply":
        engine = Engine()
        end = time.time() + args.minutes * 60
        print(f"Watching the LinkedIn chat of test lead {args.lead_id} for {args.minutes} minutes "
              "(reply on LinkedIn; Ctrl+C to stop)...", flush=True)
        while True:
            for line in engine.check_test_replies(args.lead_id, delay=True):
                print(line, flush=True)
                if line.startswith(("not a test lead", "no LinkedIn chat")):
                    return 1
            if time.time() >= end:
                break
            time.sleep(15)
    elif args.cmd == "unipile-webhook":
        st = get_settings()
        base = st.public_base_url.rstrip("/")
        if not base.startswith("https://") or "localhost" in base:
            print("Set PUBLIC_BASE_URL in .env to your Railway address (https://...) first.")
            return 1
        url = f"{base}/webhooks/unipile?secret={st.webhook_secret}"
        li = Engine().li
        try:
            existing = [w for w in li.list_webhooks() if str(w.get("url", "")).startswith(f"{base}/webhooks/unipile")]
            if existing:
                print(f"Already registered (id {existing[0].get('id')}). Nothing to do.")
                return 0
            created = li.create_webhook(url)
        except LinkedInError as e:
            print("Unipile error:", e)
            if "service api key" in str(e).lower() or "insufficient_permissions" in str(e).lower():
                print("\nUnipile needs a *Service Key* for webhooks. Either:")
                print("  A) Unipile dashboard > API Keys > Service Keys > Create Service Key, put it in .env as")
                print("     UNIPILE_SERVICE_KEY=...   then run this command again; or")
                print("  B) Unipile dashboard > Webhooks > Add endpoint, and paste this Endpoint URL:")
                print(f"     {url}")
                print(f"     Event types: {', '.join(WEBHOOK_EVENTS)}")
            return 1
        print(f"Webhook registered (id {created.get('id')}) for: {', '.join(created.get('trigger_events', []))}")
        if created.get("secret"):
            print("\nOptional extra security: add this to Railway Variables (and .env):")
            print(f"  UNIPILE_WEBHOOK_SECRET={created['secret']}")
    elif args.cmd == "rotate-db-password":
        return _rotate_db_password()
    elif args.cmd == "preview":
        return _preview(args.client_id, args.count, args.out)
    elif args.cmd == "buyer-list":
        print(Engine().build_buyer_list(args.client_id))
    elif args.cmd == "guarantee":
        e = Engine()
        with session_scope() as s:
            for c in s.execute(select(Client).where(Client.live_since.is_not(None)).order_by(Client.id)).scalars():
                g = e.client_stats(s, c, 7)["first_month_guarantee"]
                flag = "NEXT MONTH FREE" if g.get("next_month_free") else (
                    "in first month" if g.get("days_live", 0) < 30 else "ok")
                print(f"{c.id:>3}  {c.name:<28} live {g.get('days_live', 0):>3} days  "
                      f"first-30-day sales: {g.get('sales_in_first_30_days', 0):>2}  -> {flag}")
    elif args.cmd in ("ghl-pipeline", "ghl-pipelines"):
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            missing = [f for f in ("ghl_token", "ghl_location_id") if not getattr(c, f)]
            if missing:
                print("Missing:", ", ".join(missing))
                print(f"Run:  python -m closer.cli set {c.id} " + " ".join(f"{f}=..." for f in missing))
                print("Location ID = the part after /location/ in the GHL address bar.")
                return 1
            ghl = GHLClient(c)
            try:
                if args.cmd == "ghl-pipelines":
                    for p in ghl.list_pipelines():
                        mark = "  <- used by the AI" if p.get("id") == c.ghl_pipeline_id else ""
                        print(f"'{p.get('name')}'{mark}")
                        print("   stages: " + ", ".join(st.get("name", "") for st in p.get("stages", [])))
                    print(f"\nUse one:  python -m closer.cli ghl-pipeline {c.id} --name \"Pipeline name\"")
                    return 0
                overrides = {}
                for pair in args.map or []:
                    key, sep, stage = pair.partition("=")
                    if sep:
                        overrides[key.strip()] = stage.strip()
                name = args.name or c.ghl_pipeline_name or "DCL AI Closer"
                c.ghl_pipeline_id, c.ghl_stage_ids, report = ghl.detect_pipeline(name, overrides)
                c.ghl_pipeline_name = name
            except CRMError as e:
                print("GHL error:", e)
                return 1
            print(f"Pipeline linked: '{name}'. The AI moves cards like this:")
            for line in report:
                print("  " + line)
            print("\nTo change one:  python -m closer.cli ghl-pipeline", c.id,
                  f'--name "{name}" --map link_sent="Proposal Sent"')
    elif args.cmd == "ghl-test":
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            ghl = GHLClient(c)
            ghl.dry_run = False
            if not ghl.configured:
                print("Missing GHL details. First run:\n  python -m closer.cli set "
                      f"{c.id} ghl_token=pit-... ghl_location_id=...")
                return 1
            try:
                names = [p.get("name") for p in ghl.list_pipelines()]
                print("1/3 Connected to GHL. Pipelines found:", ", ".join(names) or "none")
                if not (c.ghl_pipeline_id and c.ghl_stage_ids):
                    print("2/3 Pipeline not linked yet. Run: python -m closer.cli ghl-pipeline", c.id)
                else:
                    print("2/3 Pipeline linked:", len(c.ghl_stage_ids), "stages")
                test = Lead(client_id=c.id, provider_id="ghl-test", name="DCL Test Lead",
                            headline="Test contact created by DCL AI Closer - you can delete it",
                            profile_url="https://www.linkedin.com", source="connection test",
                            score=10, score_reason="connection test", status="new")
                ghl.ensure_contact(test)
                print(f"3/3 Test contact created: id={test.ghl_contact_id}"
                      + (f", card in 'New Lead': {test.ghl_opportunity_id}" if test.ghl_opportunity_id else ""))
                print("Open GHL -> Contacts and look for 'DCL Test Lead'. Delete it when done.")
            except CRMError as e:
                print("GHL error:", e)
                return 1
    elif args.cmd == "linkedin-link":
        st = get_settings()
        base = st.public_base_url.rstrip("/")
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            token, name = c.public_token, c.name
        if args.direct:
            li = Engine().li
            if not li.configured:
                print("Add UNIPILE_DSN and UNIPILE_API_KEY to .env first.")
                return 1
            expires = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
            try:
                url = li.hosted_auth_link(state=token, redirect_uri=f"{base}/linkedin-connected", expires_iso=expires)
            except LinkedInError as e:
                print("Unipile error:", e)
                return 1
            print(f"Secure Unipile login link for {name} (valid 24 hours):\n\n  {url}\n")
        else:
            if "localhost" in base or "127.0.0.1" in base:
                print("PUBLIC_BASE_URL in .env is localhost - set it to your Railway address first.")
                return 1
            print(f"Send this personal link to {name}. It opens a secure LinkedIn login (they never share their")
            print("password with you), and their account is saved automatically when they finish:\n")
            print(f"  {base}/connect/{token}\n")
            print("Valid any time - each click creates a fresh secure login.")
    elif args.cmd == "linkedin-test":
        li = Engine().li
        if not li.configured:
            print("Add UNIPILE_DSN (the API address) and UNIPILE_API_KEY to .env first.")
            return 1
        print("Unipile API address:", li.base)
        print("API key:", f"...{li.api_key[-4:]} (last 4 characters - compare with the key in the Unipile dashboard)")
        if args.raw:
            try:
                raw = li.raw_accounts()
            except LinkedInError as e:
                print("Unipile error:", e)
                return 1
            print(json.dumps(raw, indent=2)[:3000])
            return 0
        try:
            accounts = li.list_accounts()
        except LinkedInError as e:
            print("Unipile error:", e)
            print("Paste this output to your developer.")
            return 1
        print(f"Key works. LinkedIn accounts connected: {len(accounts)}")
        for a in accounts:
            print(f"  id={a['id']}  name={a['name']}  {a['username']}")
    elif args.cmd == "linkedin-check":
        status = Engine().refresh_linkedin_status(args.client_id)
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            print(f"Unipile says: {status or 'unknown (could not ask)'}  ->  AI: "
                  f"{'working on LinkedIn' if c.linkedin_status == 'ok' else 'PAUSED on LinkedIn'}")
            if c.linkedin_status != "ok":
                if c.last_error:
                    print(f"Reason: {c.last_error[:300]}")
                print("\nReconnect: open the Unipile dashboard > Accounts > the LinkedIn account > Reconnect, or send "
                      f"the client this link:\n  {get_settings().public_base_url.rstrip('/')}/connect/{c.public_token}"
                      f"\nThen run: python -m closer.cli linkedin-check {c.id}")
    elif args.cmd == "linkedin-sync":
        li = Engine().li
        if not li.configured:
            print("Add UNIPILE_DSN and UNIPILE_API_KEY to .env first.")
            return 1
        try:
            accounts = li.list_accounts()
        except LinkedInError as e:
            print("Unipile error:", e)
            return 1
        with session_scope() as s:
            taken = {a for a in s.execute(select(Client.unipile_account_id)
                                          .where(Client.id != args.client_id)).scalars() if a}
        free = [a for a in accounts if a["id"] not in taken]
        if len(free) != 1:
            print("LinkedIn accounts in Unipile not used by another client:" if free else
                  "No free LinkedIn account in Unipile (connect one first).")
            for a in free:
                print(f"  id={a['id']}  name={a['name']}  connected {a['created_at']}")
            if free:
                print(f"Save the right one:  python -m closer.cli set {args.client_id} unipile_account_id=ID")
            return 1
        acc = free[0]
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            c.unipile_account_id = acc["id"]
            c.linkedin_status, c.linkedin_status_at = "ok", utcnow()
            if c.linkedin_connected_at is None:
                c.linkedin_connected_at = utcnow()  # warm-up starts today
            if acc["provider_id"]:
                c.linkedin_provider_id = acc["provider_id"]
            print(f"{c.name}: LinkedIn connected (account {acc['id']}"
                  + (f", {acc['username']}" if acc["username"] else "") + ")")
    elif args.cmd == "run":
        print(getattr(Engine(), args.job)(args.client_id))
    elif args.cmd == "show":
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            for col in Client.__table__.columns:
                value = getattr(c, col.name)
                if col.name == "ghl_token" and value:
                    value = value[:8] + "..." + " (hidden)"
                print(f"{col.name:<22} {value}")
    elif args.cmd == "set":
        editable = {c.name for c in Client.__table__.columns} - {"id", "created_at", "search_state", "ghl_stage_ids"}
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            for pair in args.values:
                field, sep, value = pair.partition("=")
                if not sep or field not in editable:
                    print(f"Skipped '{pair}'. Use field=value. Fields: {', '.join(sorted(editable))}")
                    continue
                if field == "ghl_location_id" and "/location/" in value:
                    value = value.split("/location/", 1)[1].split("/")[0]  # full GHL address pasted -> keep the ID
                    print(f"(took the Location ID from the address: {value})")
                value = value.strip()
                col_type = Client.__table__.columns[field].type.python_type
                if col_type is bool:
                    value = value.lower() in ("1", "true", "yes")
                elif col_type is int:
                    value = int(value)
                elif col_type is dict:
                    value = json.loads(value or "{}")
                setattr(c, field, value)
                if field == "unipile_account_id" and value:
                    c.linkedin_status, c.linkedin_status_at = "ok", utcnow()
                    c.linkedin_connected_at = c.linkedin_connected_at or utcnow()  # warm-up starts today
                print(f"{c.name}: {field} saved")
    elif args.cmd == "stats":
        e = Engine()
        with session_scope() as s:
            print(json.dumps(e.client_stats(s, s.get(Client, args.client_id)), indent=2))
    return 0


def _rotate_db_password() -> int:
    """Change the Postgres password from your Mac, then tell Railway the new one."""
    import secrets

    from sqlalchemy import text

    from .db import get_engine

    if database_label().startswith("LOCAL"):
        print("Your .env points to the LOCAL file - set DATABASE_URL to Railway's DATABASE_PUBLIC_URL first.")
        return 1
    new = secrets.token_hex(24)  # letters and digits only: safe inside URLs
    with get_engine().begin() as conn:
        conn.execute(text(f"ALTER ROLE CURRENT_USER WITH PASSWORD '{new}'"))
    print("Database password changed. Now, within the next few minutes:\n")
    print("1. Railway -> Postgres -> Variables (the LIST, not the Raw Editor)")
    print("   -> POSTGRES_PASSWORD -> ... -> Edit -> paste this new value:\n")
    print(f"      {new}\n")
    print("   If PGPASSWORD shows its own value (not ${{POSTGRES_PASSWORD}}), set it to the same value.")
    print("2. Click Details: it must list only the password change(s). Then Deploy.")
    print("3. Copy the new DATABASE_PUBLIC_URL (eye icon) into your Mac's .env as DATABASE_URL.")
    print("4. Check:  python -m closer.cli status   and the /health page.")
    return 0


def _add_test_lead(client_id: int, profile: str) -> int:
    """A person the owner knows, used to test the whole flow for real while everything else is in DRY_RUN."""
    from .crm import safe
    from .linkedin import creator_slug

    engine = Engine()
    slug = creator_slug(profile) or profile.strip()
    with session_scope() as s:
        c = s.get(Client, client_id)
        account = c.unipile_account_id
    try:
        p = engine.li.get_profile(account, slug)
    except LinkedInError as e:
        print("Unipile error:", e)
        return 1
    if not p:
        print("Could not read that LinkedIn profile (is Unipile configured and LinkedIn connected?)")
        return 1
    with session_scope() as s:
        c = s.get(Client, client_id)
        lead = s.execute(select(Lead).where(Lead.client_id == client_id, Lead.provider_id == p["id"])).scalar_one_or_none()
        if lead is None:
            lead = Lead(client_id=client_id, provider_id=p["id"])
            s.add(lead)
        lead.public_identifier, lead.name, lead.headline = p["public_identifier"], p["name"], p["headline"]
        lead.profile_url, lead.location, lead.about = p["profile_url"], p["location"], p["about"]
        lead.is_connected, lead.is_test, lead.status = p["is_connected"], True, "new"
        lead.score, lead.score_reason = 10, "Test lead added by the owner"
        lead.source, lead.source_type = "test lead (added by hand)", "test"
        lead.intent_signal = lead.intent_signal or "Interested in learning how AI can help their work"
        s.flush()
        crm = engine.crm_factory(c)
        safe(crm.ensure_contact, lead)
        safe(crm.add_tags, lead, ["test-lead"])
        print(f"Test lead #{lead.id}: {lead.name} - {lead.headline}")
        print(f"  {'already connected (the AI will send a message)' if lead.is_connected else 'not connected (the AI will send a connection request with a note)'}")
        print(f"\nWhen ready:  python -m closer.cli test-send {lead.id}")
    return 0


def _send_now(client_id: int, count: int) -> int:
    """Start today's outreach now from the Mac (same rules as the server: caps, working hours, pauses)."""
    from . import safety

    st = get_settings()
    if st.dry_run:
        print("DRY_RUN=true in your .env - nothing real would be sent (and leads would be marked as invited).\n"
              "Set DRY_RUN=false in .env (and in Railway Variables), then run this again.")
        return 1
    with session_scope() as s:
        c = s.get(Client, client_id)
        if not c:
            print("Client not found")
            return 1
        if not c.active:
            print(f"{c.name} is inactive - run: python -m closer.cli activate {c.id}")
            return 1
        if not safety.in_working_hours(c):
            print(f"Outside working hours for {c.name} ({safety.local_now(c).strftime('%a %H:%M')} {c.timezone}). "
                  "New requests only go out Mon-Fri 8:00-19:00 - try again then.")
            return 1
        left = safety.remaining_invites(s, c)
        waiting = s.execute(select(func.count(Lead.id)).where(Lead.client_id == c.id, Lead.status == "new")
                            ).scalar_one()
        print(f"{c.name}: up to {min(count, left + safety.remaining_cold_messages(s, c))} sends now "
              f"({left} invitations left today, {waiting} new leads waiting).")
        print("Random 45-180 s pause between sends, so 25 take about an hour - keep this window open.\n")
    sent = Engine().send_outreach(client_id, max_sends=count)
    print(f"\nDone: {sent} connection request(s) / DM(s) sent. Check GHL (tag 'invited') and LinkedIn > My Network > "
          "Manage invitations > Sent.")
    return 0


def _status() -> int:
    """One screen to see if every client's AI is healthy."""
    from sqlalchemy import func

    from . import safety
    from .models import CLOSED, INTERESTED, LINK_SENT, NEW, Message

    def ago(dt):
        if not dt:
            return ""
        hours = (utcnow() - dt).total_seconds() / 3600
        return f"{int(hours)}h ago" if hours < 48 else f"{int(hours / 24)}d ago"

    print(f"Database: {database_label()}\n")
    with session_scope() as s:
        clients = s.execute(select(Client).order_by(Client.id)).scalars().all()
        if not clients:
            print("No clients yet.")
            return 0
        for c in clients:
            def count(model, *conds):
                return s.execute(select(func.count(model.id)).where(*conds)).scalar_one()

            day_start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            li = {"ok": "connected", "disconnected": "DISCONNECTED - send reconnect link",
                  "unknown": "connected" if c.unipile_account_id else "not connected"}[c.linkedin_status or "unknown"]
            if not c.unipile_account_id:
                li = "not connected"
            warm = safety.warmup_day(c)
            wdays = safety.warmup_length(c)
            warm_txt = "" if warm is None else (f" (warm-up day {warm}/{wdays})" if warm < wdays else "")
            print(f"[{c.id}] {c.name}  -  {'ACTIVE' if c.active else 'inactive'}")
            print(f"     LinkedIn:   {li}")
            print(f"     GHL:        {'connected' if c.ghl_token and c.ghl_location_id else 'not connected'}"
                  f"{'' if c.ghl_stage_ids else ' (pipeline not linked)'}")
            print(f"     Today:      invites {safety.sent_today(s, c, ('invite',))}/{safety.invite_cap(c)}, "
                  f"messages {safety.sent_today(s, c, safety.COLD_KINDS)}/{safety.message_cap(c)}"
                  f"{warm_txt}, replies in {count(Message, Message.client_id == c.id, Message.direction == 'in', Message.created_at >= day_start)}")
            print(f"     This week:  invites {safety.invites_last_7_days(s, c)}/{get_settings().weekly_invite_cap}, "
                  f"invitations waiting for acceptance: {count(Lead, Lead.client_id == c.id, Lead.status == 'invited')}")
            waiting = count(Lead, Lead.client_id == c.id, Lead.status == NEW)
            reasons = []
            if get_settings().dry_run:
                reasons.append("DRY_RUN=true - nothing real is sent to normal leads (Railway Variables: DRY_RUN=false)")
            if not c.active:
                reasons.append(f"client is inactive (python -m closer.cli activate {c.id})")
            if not safety.in_working_hours(c):
                reasons.append(f"outside working hours now ({safety.local_now(c).strftime('%a %H:%M')} {c.timezone}; "
                               "new requests go out Mon-Fri 8:00-19:00)")
            if safety.remaining_invites(s, c) <= 0:
                reasons.append("today's/this week's invitation limit is reached")
            if warm is not None and warm < wdays:
                reasons.append(f"warm-up: today's limit is {safety.invite_cap(c)} invites, rising to "
                               f"{c.daily_invite_cap or get_settings().daily_invite_cap} by day "
                               f"{wdays} (config/clients.json \"warmup_days\": 0 for the full limit now)")
            if waiting < safety.invite_cap(c):
                reasons.append(f"only {waiting} new leads waiting (python -m closer.cli run find_leads {c.id})")
            last = (c.search_state or {}).get("last_search")
            if last:
                print(f"     Last search: {last.get('at', '')[:16].replace('T', ' ')} UTC - found {last.get('found', 0)}, "
                      f"new {last.get('new', 0)}, outside countries/excluded {last.get('excluded', 0)}, "
                      f"scored {last.get('scored', 0)}, good (7+) {last.get('qualified', 0)}"
                      + (", stopped by LinkedIn rate limit" if last.get("rate_limited") else ""))
                if last.get("scored") and last.get("qualified", 0) * 5 < last.get("scored", 0):
                    reasons.append(f"few good leads: only {last.get('qualified', 0)} of {last.get('scored', 0)} scored "
                                   "people were a good fit (see 'Last search')")
            print(f"     Mode:       {'TEST (DRY_RUN)' if get_settings().dry_run else 'LIVE'}")
            for r in reasons:
                print(f"     Why fewer:  {r}")
            print(f"     Leads:      {waiting} waiting, "
                  f"{count(Lead, Lead.client_id == c.id, Lead.status.in_((INTERESTED, LINK_SENT)))} hot, "
                  f"{count(Lead, Lead.client_id == c.id, Lead.needs_human.is_(True), Lead.status.notin_(CLOSED))} need a human, "
                  f"{count(Lead, Lead.client_id == c.id, Lead.status == 'won')} won")
            if c.last_error:
                print(f"     Last error: {ago(c.last_error_at)} - {c.last_error[:160]}")
            print()
    return 0


def _preview(client_id: int, count: int, out_path: str | None) -> int:
    """Write sample messages for real or sample leads. Nothing is saved or sent."""
    from .brain import BrainError
    from .models import Message

    engine = Engine()
    with session_scope() as s:
        client = s.get(Client, client_id)
        s.expunge(client)
        real = s.execute(select(Lead).where(Lead.client_id == client_id, Lead.status == "new")
                         .order_by(Lead.score.desc()).limit(count)).scalars().all()
        people = [dict(name=x.name, headline=x.headline, location=x.location, about=x.about, source=x.source,
                       source_type=x.source_type, signal=x.intent_signal, angle=x.angle) for x in real]
    if len(people) < count:  # no real leads yet: Claude invents people who match this client's ideal buyer
        print("Creating sample leads that match the ideal buyer...", flush=True)
        try:
            samples = engine.brain.sample_leads(client, count - len(people))
        except BrainError as e:
            print("AI error:", e)
            return 1
        people += [dict(name=x.name, headline=x.headline, location=x.location, about="",
                        source="commented on a post about the topic", source_type="post_comment",
                        signal=x.signal, angle="") for x in samples]

    kind = "real AI (Claude)" if engine.brain.__class__.__name__ == "ClaudeBrain" else "FAKE AI (set ANTHROPIC_API_KEY)"
    lines = [f"# Sample messages for {client.name}", "",
             f"Written by the {kind}. Nothing was sent. Links show as a placeholder.", ""]
    total = len(engine.settings.followup_schedule)

    def say(text=""):
        lines.append(text)
        print(text)

    for p in people:
        lead = Lead(name=p["name"], headline=p["headline"], location=p["location"], about=p["about"],
                    source=p["source"], source_type=p["source_type"], intent_signal=p["signal"], angle=p["angle"],
                    status="contacted", token="PREVIEW")
        lead.messages = []
        print(f"\nWriting messages for {lead.name} (about 1 minute)...", flush=True)
        try:
            say(f"## {lead.name} - {lead.headline}")
            if lead.intent_signal:
                say(f"_Why now: {lead.intent_signal}_")
            note = engine.brain.write_opener(client, lead, as_invite_note=True)
            say(f"\n**Connection request note** ({len(note)} characters):\n> {note}")
            opener = engine.brain.write_opener(client, lead, as_invite_note=False)
            say(f"\n**First message** (if already connected):\n> {opener}")
            lead.messages.append(Message(direction="out", kind="opener", text=opener))
            f1 = engine.brain.write_followup(client, lead, 1, total, 2)
            say(f"\n**Follow-up 1 of {total}** (day 2, no reply):\n> {f1}")
            lead.messages.append(Message(direction="out", kind="followup", text=f1))
            last = engine.fill_link(engine.brain.write_followup(client, lead, total, total, 14), lead, force=True)
            say(f"\n**Last follow-up** (day 14):\n> {last}")
            for question in ("Sounds interesting - how much is it and how does it work?",
                             "Hmm, is this message automated?"):
                lead.messages.append(Message(direction="in", kind="inbound", text=question))
                d = engine.brain.decide_reply(client, lead)
                answer = engine.fill_link(d.reply, lead, force=d.include_checkout_link) if d.reply else "(no reply)"
                action = "handed to the client, nothing sent" if (d.needs_human or d.intent == "asked_if_ai") \
                    else "sent automatically"
                say(f"\n**Lead:** _{question}_\n**AI ({d.intent}, {action}):**\n> {answer}")
                lead.messages.pop()
            say("\n---\n")
        except BrainError as e:
            say(f"\nAI error: {e}")
            return 1
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines).replace(engine.tracking_link(Lead(token="PREVIEW")), "[checkout link]"))
        print(f"Saved to {out_path} - open it in VS Code (right-click > Open Preview) or send it to the client.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
