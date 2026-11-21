"""Database connection. Works with SQLite (local) and Postgres (production)."""

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    """Current UTC time without tzinfo (stored the same way in every database)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


_engine = None
_SessionLocal = None


def database_url() -> str:
    url = get_settings().database_url
    # Railway/Heroku give "postgres://..."; SQLAlchemy needs the psycopg driver name.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg://" + url[len(prefix):]
    return url


def database_label() -> str:
    """Where we're connected, without the password: 'LOCAL file closer.db' or 'LIVE postgres at host'."""
    url = database_url()
    if url.startswith("sqlite"):
        return f"LOCAL file {url.split('///')[-1]}"
    host = url.split("@")[-1].split("/")[0]
    return f"LIVE postgres at {host}"


def get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        url = database_url()
        kwargs = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {"pool_pre_ping": True}
        _engine = create_engine(url, **kwargs)
        _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def reset_engine(url: str | None = None):
    """Used by tests to point at a fresh database."""
    global _engine, _SessionLocal
    _engine = None
    _SessionLocal = None
    if url:
        get_settings().database_url = url


class OldDatabaseError(RuntimeError):
    pass


def init_db():
    """Bring the database up to date with migrations (migrations/versions). Safe to run on every start:
    new tables/columns are added, existing client data is kept."""
    import logging

    logging.getLogger("alembic").setLevel(logging.WARNING)  # before importing alembic (it logs on import)

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import inspect

    from . import models  # noqa: F401  (registers tables)

    tables = set(inspect(get_engine()).get_table_names())
    if "clients" in tables and "alembic_version" not in tables:
        raise OldDatabaseError(
            "This database was created before migrations existed. If it only holds test data, delete it "
            "(e.g. rm closer.db) and run the command again.")
    root = Path(__file__).resolve().parents[1]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "migrations"))
    with get_engine().begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "head")


@contextmanager
def session_scope():
    get_engine()
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
