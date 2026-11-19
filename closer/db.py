"""Database connection. Works with SQLite (local) and Postgres (production)."""

from contextlib import contextmanager
from datetime import datetime, timezone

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


def get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        url = get_settings().database_url
        # Railway/Heroku give "postgres://..."; SQLAlchemy needs the psycopg driver name.
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+psycopg://" + url[len(prefix):]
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


def init_db():
    from . import models  # noqa: F401  (registers tables)

    Base.metadata.create_all(get_engine())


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
