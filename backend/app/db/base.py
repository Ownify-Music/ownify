"""The async engine (SQLite or PostgreSQL), session factory, declarative base."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import BigInteger, Integer, event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings
from app.db.address import engine_address
from app.db.serialization import store_json

logger = logging.getLogger(__name__)

_settings = get_settings()


engine = create_async_engine(
    engine_address(_settings),
    echo=False,
    future=True,
    json_serializer=store_json,
    # a server may have been restarted since a connection was used
    pool_pre_ping=bool(_settings.database_url.strip()),
)

SessionFactory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

_PRAGMAS: tuple[str, ...] = (
    "PRAGMA journal_mode=WAL",
    "PRAGMA synchronous=NORMAL",
    "PRAGMA foreign_keys=ON",
    "PRAGMA busy_timeout=5000",
)


def _set_sqlite_pragmas(dbapi_connection: Any, _record: Any) -> None:
    """Apply WAL-mode connection pragmas to every pooled connection.

    WAL allows one writer and many readers concurrently, eliminating
    SQLITE_BUSY contention between concurrent background tasks, webhooks,
    and API reads. synchronous=NORMAL is the documented safe pairing with
    WAL, busy_timeout makes short lock overlaps wait instead of failing,
    and foreign_keys enables SQLite's per-connection FK enforcement.
    """
    cursor = dbapi_connection.cursor()
    try:
        for pragma in _PRAGMAS:
            try:
                cursor.execute(pragma)
            except Exception:
                logger.exception("SQLite pragma failed: %s", pragma)
                raise
    finally:
        cursor.close()


if engine.dialect.name == "sqlite":
    event.listens_for(engine.sync_engine, "connect")(_set_sqlite_pragmas)


def apply_sqlite_pragmas(sync_engine: Any) -> None:
    """Register the pragma listener on an arbitrary engine (tests, tooling)."""
    event.listen(sync_engine, "connect", _set_sqlite_pragmas)


# an id of a person or a chat: more than 32 bits (SQLite has one integer type)
TELEGRAM_ID = BigInteger().with_variant(Integer(), "sqlite")


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""
