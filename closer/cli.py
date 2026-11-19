"""Command line tool for DCL.

    python -m closer.cli init-db
    python -m closer.cli add-client examples/client_example.json [--activate]
    python -m closer.cli list-clients
    python -m closer.cli activate 1
    python -m closer.cli ghl-pipeline 1            # read stage ids from the client's GHL pipeline
    python -m closer.cli linkedin-link 1           # link for the client to connect LinkedIn
    python -m closer.cli run find_leads 1          # run a job now
    python -m closer.cli stats 1
"""

import argparse
import json
import logging
import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from .config import get_settings
from .crm import GHLClient
from .db import init_db, session_scope
from .engine import Engine
from .models import Client


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(prog="closer")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db")
    a = sub.add_parser("add-client")
    a.add_argument("file")
    a.add_argument("--activate", action="store_true")
    sub.add_parser("list-clients")
    for name in ("activate", "deactivate", "ghl-pipeline", "linkedin-link", "stats"):
        sub.add_parser(name).add_argument("client_id", type=int)
    r = sub.add_parser("run")
    r.add_argument("job", choices=["find_leads", "send_outreach", "run_followups", "weekly_report"])
    r.add_argument("client_id", type=int)
    args = p.parse_args(argv)

    init_db()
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
            print(f"{c.name}: active={c.active}")
    elif args.cmd == "ghl-pipeline":
        with session_scope() as s:
            c = s.get(Client, args.client_id)
            c.ghl_pipeline_id, c.ghl_stage_ids = GHLClient(c).detect_pipeline()
            print("Pipeline:", c.ghl_pipeline_id, json.dumps(c.ghl_stage_ids, indent=2))
    elif args.cmd == "linkedin-link":
        st = get_settings()
        base = st.public_base_url.rstrip("/")
        expires = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        url = Engine().li.hosted_auth_link(str(args.client_id), f"{base}/webhooks/unipile?secret={st.webhook_secret}",
                                           f"{base}/linkedin-connected", expires)
        print("Send this link to the client:\n", url)
    elif args.cmd == "run":
        print(getattr(Engine(), args.job)(args.client_id))
    elif args.cmd == "stats":
        e = Engine()
        with session_scope() as s:
            print(json.dumps(e.client_stats(s, s.get(Client, args.client_id)), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
