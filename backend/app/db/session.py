"""Database connection, tuned for Neon: small pool, pre-ping, and patience for cold starts."""

import logging
import time
from collections.abc import Callable
from typing import TypeVar

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ApiError

logger = logging.getLogger(__name__)
T = TypeVar("T")


def build_engine(url: str) -> Engine:
    return create_engine(
        url,
        pool_size=2,
        max_overflow=1,
        pool_timeout=10,
        pool_pre_ping=True,  # Neon closes idle connections when it scales to zero.
        pool_recycle=240,
        connect_args={
            "connect_timeout": 10,
            # Neon's pooled endpoint is PgBouncer in transaction mode.
            "prepare_threshold": None,
        },
    )


class Database:
    def __init__(self, url: str | None) -> None:
        self.engine = build_engine(url) if url else None
        self._sessions = sessionmaker(self.engine, expire_on_commit=False) if url else None

    @property
    def configured(self) -> bool:
        return self.engine is not None

    def run(self, work: Callable[[Session], T], attempts: int = 3) -> T:
        """Run one transaction, retrying connection failures while Neon wakes up."""
        if self._sessions is None:
            raise ApiError(503, "database_unavailable", "Storage is not configured.")
        for attempt in range(1, attempts + 1):
            try:
                with self._sessions.begin() as session:
                    return work(session)
            except (OperationalError, PoolTimeout, DBAPIError) as error:
                disconnected = getattr(error, "connection_invalidated", False)
                transient = isinstance(error, OperationalError | PoolTimeout) or disconnected
                if not transient:
                    raise
                # The driver message can contain the host name, so only the type is logged.
                logger.warning(
                    "database attempt failed",
                    extra={"attempt": attempt, "error_type": type(error).__name__},
                )
                if attempt < attempts:
                    time.sleep(0.5 * 2 ** (attempt - 1))
        raise ApiError(
            503,
            "database_unavailable",
            "Storage is temporarily unavailable. Please try again in a moment.",
            {"Retry-After": "5"},
        )

    def is_reachable(self) -> bool:
        try:
            self.run(lambda session: session.execute(text("SELECT 1")), attempts=1)
        except ApiError:
            return False
        return True

    def close(self) -> None:
        if self.engine is not None:
            self.engine.dispose()
