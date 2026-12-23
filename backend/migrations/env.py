"""Alembic environment. Uses DATABASE_URL_DIRECT when set, otherwise DATABASE_URL.

Neon recommends a direct (non "-pooler") connection for schema changes.
"""

import os

from alembic import context

from app.core.config import Settings
from app.db.models import Base
from app.db.session import build_engine


def database_url() -> str:
    direct = os.environ.get("DATABASE_URL_DIRECT", "").strip()
    settings = Settings(database_url=direct) if direct else Settings()
    if settings.sqlalchemy_url is None:
        raise SystemExit("Set DATABASE_URL (or DATABASE_URL_DIRECT) before running migrations.")
    return settings.sqlalchemy_url


if context.is_offline_mode():
    context.configure(url=database_url(), target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = build_engine(database_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
