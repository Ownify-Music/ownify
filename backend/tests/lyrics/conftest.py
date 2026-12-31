"""Fixtures shared by the tests of this folder."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.lyrics.runs import JA_READING, KO_READING

import app.db.models  # noqa: F401
from app.db.base import Base
from app.lyrics import romanizer


@pytest.fixture
def fake_romanization(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch the CJK backends with fixed, dependency-free readings."""
    readings = {
        romanizer.SCRIPT_JAPANESE: JA_READING,
        romanizer.SCRIPT_KOREAN: KO_READING,
        romanizer.SCRIPT_CHINESE: "Ni hao",
    }

    def _fake_romanize(_text: str, script: str) -> str | None:
        return readings.get(script)

    monkeypatch.setattr(romanizer, "romanize", _fake_romanize)


@pytest.fixture
async def db_session(tmp_path: Path) -> AsyncSession:
    # A file database, as in production: every session gets its own
    # connection. An in-memory aiosqlite engine uses a StaticPool — ONE
    # connection shared by all sessions — so while the pipeline processes
    # tracks concurrently, one session's ROLLBACK on close discarded another
    # track's not-yet-committed UPDATE, and the test failed at random.
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'lyrics.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.fixture
def session_factory(db_session: AsyncSession) -> async_sessionmaker[AsyncSession]:
    engine = db_session.bind
    return async_sessionmaker(engine, expire_on_commit=False)
