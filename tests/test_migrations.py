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
