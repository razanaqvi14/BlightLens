"""Apply database migrations: `python -m app.db.migrate`. Does nothing without a database URL."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.config import get_settings


def main() -> None:
    if not os.environ.get("DATABASE_URL_DIRECT") and get_settings().database_url is None:
        print("No DATABASE_URL is set: skipping migrations. Results will not be stored.")
        return
    command.upgrade(Config(Path(__file__).parents[2] / "alembic.ini"), "head")
    print("Database schema is up to date.")


if __name__ == "__main__":
    main()
