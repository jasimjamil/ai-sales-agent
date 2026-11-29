"""Client settings as code: config/clients.json is applied to the database when the server starts.

So the owner changes a client's settings by editing that file and pushing to main - Railway redeploys and the
server applies them, no laptop commands needed. Each client's entry is applied only when it changed (a hash is
kept in search_state), so settings changed later with closer.cli are not overwritten on every restart.
"""

import hashlib
import json
import logging
from pathlib import Path

from sqlalchemy.orm.attributes import flag_modified

from .config import get_settings
from .db import session_scope, utcnow
from .models import Client

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
NOT_EDITABLE = {"id", "created_at", "public_token", "search_state", "ghl_stage_ids"}


def apply_client_config(path: Path | None = None) -> list[str]:
    if path is None:
        name = get_settings().client_config_file
        if not name:
            return []
        path = Path(name) if Path(name).is_absolute() else ROOT / name
    if not path.exists():
        return []
    try:
        entries = json.loads(path.read_text(encoding="utf-8")).get("clients", [])
    except (OSError, ValueError) as e:
        log.warning("config/clients.json could not be read: %s", e)
        return []
    columns = {c.name for c in Client.__table__.columns} - NOT_EDITABLE
    done = []
    with session_scope() as session:
        for entry in entries:
            client = session.get(Client, entry.get("id"))
            if not client:
                log.warning("config/clients.json: client %s not found", entry.get("id"))
                continue
            fields = {k: v for k, v in entry.items() if k in columns}
            digest = hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()[:16]
            state = dict(client.search_state or {})
            if state.get("config_hash") == digest:
                continue
            old_account = client.unipile_account_id
            for key, value in fields.items():
                setattr(client, key, value)
            if fields.get("unipile_account_id") and fields["unipile_account_id"] != old_account:
                client.linkedin_status, client.linkedin_status_at = "ok", utcnow()  # new account: try it
                client.linkedin_connected_at = client.linkedin_connected_at or utcnow()
                if (client.last_error or "").startswith("LinkedIn disconnected"):
                    client.last_error = ""
            if fields.get("active") and client.live_since is None:
                client.live_since = utcnow()
            state["config_hash"] = digest
            client.search_state = state
            flag_modified(client, "search_state")
            done.append(f"{client.name}: {', '.join(sorted(fields))}")
            log.info("config/clients.json applied to client %s: %s", client.id, sorted(fields))
    return done
