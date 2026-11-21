"""The database schema is managed by migrations (migrations/versions)."""

import sqlite3

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from closer import db
from closer.db import Base, OldDatabaseError, get_engine, init_db, session_scope
from closer.models import Client


def test_models_and_migrations_match():
    """If this fails: you changed closer/models.py without a migration.
    Run: alembic revision --autogenerate -m "what changed"  (and commit the new file)."""
    with get_engine().connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata)
    assert diff == []


def test_running_migrations_again_keeps_data():
    with session_scope() as s:
        s.add(Client(name="Keep me"))
    init_db()  # e.g. a new deploy
    with session_scope() as s:
        assert s.query(Client).filter(Client.name == "Keep me").count() == 1


def test_old_database_without_migrations_gives_a_clear_message(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE clients (id INTEGER PRIMARY KEY)")
    con.commit()
    con.close()
    db.reset_engine(f"sqlite:///{path}")
    with pytest.raises(OldDatabaseError):
        init_db()


def _too_long(model, values: dict) -> list[str]:
    """Postgres rejects text longer than a String(n) column; SQLite (used in tests) doesn't check."""
    problems = []
    for key, value in values.items():
        col = model.__table__.columns.get(key)
        length = getattr(getattr(col, "type", None), "length", None)
        if length and isinstance(value, str) and len(value) > length:
            problems.append(f"{key}: {len(value)} > {length}")
    return problems


def test_example_clients_fit_postgres_column_limits():
    import json
    from pathlib import Path

    for path in (Path(__file__).resolve().parents[1] / "examples").glob("*.json"):
        assert _too_long(Client, json.load(open(path, encoding="utf-8"))) == [], path.name


def test_long_human_text_fits_everywhere():
    from closer.models import Lead

    long = "x" * 2000
    assert _too_long(Client, {"price": long, "program_name": long, "offer": long, "voice_samples": long}) == []
    assert _too_long(Lead, {"source": long, "location": long, "headline": long, "about": long}) == []
