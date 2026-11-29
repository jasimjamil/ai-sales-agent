"""config/clients.json: client settings applied by the server on every deploy."""

import json

from closer.client_config import apply_client_config
from closer.db import session_scope
from closer.models import Client


def write(tmp_path, entry):
    p = tmp_path / "clients.json"
    p.write_text(json.dumps({"clients": [entry]}))
    return p


def test_settings_are_applied_once_per_change(client_id, tmp_path):
    with session_scope() as s:
        c = s.get(Client, client_id)
        c.linkedin_status, c.last_error = "disconnected", "LinkedIn disconnected: 401"
    p = write(tmp_path, {"id": client_id, "unipile_account_id": "acc_new", "target_locations": "United Kingdom",
                         "daily_invite_cap": 20, "script": {"video_with_first_dm": True}, "unknown_field": 1})
    assert apply_client_config(p) == [f"Sara Ahmed: daily_invite_cap, script, target_locations, unipile_account_id"]
    with session_scope() as s:
        c = s.get(Client, client_id)
        assert c.unipile_account_id == "acc_new" and c.linkedin_status == "ok" and c.last_error == ""
        assert c.target_locations == "United Kingdom" and c.script == {"video_with_first_dm": True}
        c.daily_invite_cap = 5  # changed later by hand (closer.cli set)
    assert apply_client_config(p) == []  # same file: nothing re-applied, the manual change stays
    with session_scope() as s:
        assert s.get(Client, client_id).daily_invite_cap == 5
    p = write(tmp_path, {"id": client_id, "daily_invite_cap": 15})
    assert apply_client_config(p) == ["Sara Ahmed: daily_invite_cap"]  # file changed: applied again


def test_the_shipped_config_is_valid():
    from pathlib import Path
    data = json.loads((Path(__file__).resolve().parent.parent / "config" / "clients.json").read_text())
    entry = data["clients"][0]
    assert entry["id"] == 1 and entry["target_locations"] == "United States, United Kingdom"
    assert entry["daily_invite_cap"] == 20 and entry["active"] is True
    cols = {c.name for c in Client.__table__.columns}
    assert set(entry) - {"id"} <= cols
