"""Fixtures shared by the tests of this folder."""

from __future__ import annotations

from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)
from tests.api.tma_world import (
    ALLOWED_ID,
    BOT_TOKEN,
    DbEnv,
    Env,
    StubNavidrome,
    StubPlaylistImporter,
    StubProcessor,
    StubReporter,
    build_app,
)
from tests.api.track_lyrics_world import TOKEN, LyricsEnv, RecordingProcessor

import app.db.models  # noqa: F401
from app.api.v1.router import router as v1_router
from app.config import get_settings
from app.core.task_manager import TaskManager
from app.db.base import Base
from app.library.album_quality import LibraryEntry


@pytest.fixture
async def env(monkeypatch: pytest.MonkeyPatch) -> Any:
    """App under test with a valid bot token and an allowlisted user."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", str(ALLOWED_ID))
    monkeypatch.setenv("TMA_DEV_MODE", "false")
    get_settings.cache_clear()

    app = build_app(StubNavidrome(), dev_mode=False)
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield Env(app=app, client=client)

    await client.aclose()
    get_settings.cache_clear()


@pytest.fixture
async def dev_env(monkeypatch: pytest.MonkeyPatch) -> Any:
    """App under test with TMA_DEV_MODE enabled."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", str(ALLOWED_ID))
    monkeypatch.setenv("TMA_DEV_MODE", "true")
    get_settings.cache_clear()

    app = build_app(StubNavidrome(), dev_mode=True)
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield Env(app=app, client=client)

    await client.aclose()
    get_settings.cache_clear()


@pytest.fixture
async def db_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> Any:
    """DB-backed app for the queue/history/detail/creation/search tests."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", str(ALLOWED_ID))
    monkeypatch.setenv("TMA_DEV_MODE", "false")
    get_settings.cache_clear()

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'tma-test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    app = FastAPI()
    app.include_router(v1_router)
    app.state.navidrome_client = StubNavidrome()
    app.state.session_factory = factory
    app.state.task_manager = TaskManager()
    app.state.request_processor = StubProcessor()
    app.state.playlist_importer = StubPlaylistImporter()
    app.state.progress_reporter = StubReporter()

    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield DbEnv(app=app, client=client, factory=factory)

    await client.aclose()
    await app.state.task_manager.shutdown()
    await engine.dispose()
    get_settings.cache_clear()


@pytest.fixture
async def lyrics_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> AsyncIterator[LyricsEnv]:
    """App under test backed by a temporary SQLite database."""
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "7,8")
    get_settings.cache_clear()

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'ownify-test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    app = FastAPI()
    app.include_router(v1_router)
    task_manager = TaskManager()
    app.state.task_manager = task_manager
    app.state.session_factory = factory
    app.state.library_service = SimpleNamespace(
        find_album=AsyncMock(return_value=LibraryEntry("al-1", "cover-1"))
    )
    processor = RecordingProcessor()
    app.state.request_pipeline = processor

    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield LyricsEnv(
        app=app,
        client=client,
        factory=factory,
        processor=processor,
        task_manager=task_manager,
    )

    await client.aclose()
    await task_manager.shutdown()
    await engine.dispose()
    get_settings.cache_clear()
