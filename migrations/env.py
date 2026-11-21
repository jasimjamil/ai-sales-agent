"""Alembic environment: uses the app's DATABASE_URL and models."""

import sys
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from closer import models  # noqa: E402,F401  (registers tables)
from closer.db import Base, database_url  # noqa: E402

target_metadata = Base.metadata


def run(connection):
    context.configure(connection=connection, target_metadata=target_metadata,
                      render_as_batch=connection.dialect.name == "sqlite", compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is not None:  # called from closer.db.init_db()
    run(connection)
elif context.is_offline_mode():
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:  # `alembic ...` on the command line
    with create_engine(database_url()).connect() as conn:
        run(conn)
        conn.commit()
