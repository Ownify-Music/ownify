"""Contract tests for the audio backfill endpoints."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any, NamedTuple

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.db.models  # noqa: F401
from app.api.v1.router import router as v1_router
from app.audio.audio_service import AudioService
from app.config import get_settings
from app.core.task_manager import TaskManager
from app.db import repository
from app.db.base import Base

TOKEN = "test-token"
HEADERS = {"X-Internal-Token": TOKEN}


class _StubAudioService:
    """Stub AudioService: real plan_backfill grouping, recorded runs."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        repository_module: Any,
    ) -> None:
        self._session_factory = session_factory
        self._repository = repository_module
        self.backfill_runs: list[list[str]] = []
        self.album_calls: list[str] = []

    async def plan_backfill(self, force: bool) -> list[str]:
        async with self._session_factory() as session:
            return await self._repository.list_request_ids_missing_audio(
                session, force=force
            )

    async def run_backfill(self, request_ids: list[str]) -> None:
        self.backfill_runs.append(list(request_ids))
        for request_id in request_ids:
            await self.process_album_audio(request_id)

    async def process_album_audio(self, request_id: str) -> None:
        self.album_calls.append(request_id)


async def _block_forever() -> None:
    """A task body that never finishes (cancelled by the fixture shutdown)."""
    await asyncio.Event().wait()


class _Env(NamedTuple):
    app: FastAPI
    client: httpx.AsyncClient
    factory: async_sessionmaker[AsyncSession]
    service: _StubAudioService


@pytest.fixture
async def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> AsyncIterator[_Env]:
    """App under test backed by a temporary SQLite database."""
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", TOKEN)
    get_settings.cache_clear()

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'ownify-test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    app = FastAPI()
    app.include_router(v1_router)
    app.state.task_manager = TaskManager()
    app.state.session_factory = factory
    service = _StubAudioService(factory, repository)
    app.state.audio_service = service

    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield _Env(app=app, client=client, factory=factory, service=service)

    await client.aclose()
    await app.state.task_manager.shutdown()
    await engine.dispose()
    get_settings.cache_clear()


async def _wait_until(predicate: Any, timeout: float = 2.0) -> None:
    """Poll ``predicate`` until truthy or the timeout elapses."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while not predicate():
        if loop.time() >= deadline:
            raise AssertionError("condition was not met before the timeout")
        await asyncio.sleep(0.01)


async def _seed_album(
    factory: async_sessionmaker[AsyncSession],
    *,
    tracks: int = 2,
    analyzed: int = 0,
) -> str:
    """Create a request with ``tracks`` file-backed tracks, ``analyzed`` done."""
    async with factory() as session:
        row = await repository.create_request(
            session, telegram_user_id=123, source_type="text", text_query="album"
        )
        request_id = row.id
        rows = await repository.upsert_tracks_from_webhook(
            session,
            request_id,
            [
                {
                    "title": f"Track {number}",
                    "track_number": number,
                    "file_path": f"/music/Album/{number:02d} - Track {number}.flac",
                }
                for number in range(1, tracks + 1)
            ],
        )
        for track in rows[:analyzed]:
            await repository.update_track_audio(
                session,
                track.id,
                rg_track_gain=-3.8,
                rg_album_gain=-2.9,
                rg_track_peak=0.988831,
                rg_album_peak=1.0,
                loudness_lufs=-14.2,
                enc_delay=None,
                enc_padding=None,
                leading_silence_ms=None,
                trailing_silence_ms=None,
                audio_analyzed_at="2025-01-01T00:00:00+00:00",
            )
    return request_id


# ─── POST /api/v1/audio/backfill ─────────────────────────────────────────────


@pytest.mark.asyncio
async def test_backfill_returns_202_with_group_count(env: _Env) -> None:
    first = await _seed_album(env.factory, tracks=2)
    second = await _seed_album(env.factory, tracks=2, analyzed=1)

    response = await env.client.post("/api/v1/audio/backfill", headers=HEADERS)

    assert response.status_code == 202
    assert response.json() == {"queued": 2}
    await _wait_until(lambda: bool(env.service.backfill_runs))
    groups = env.service.backfill_runs[0]
    assert sorted(groups) == sorted([first, second])
    assert env.service.album_calls == groups


@pytest.mark.asyncio
async def test_backfill_default_skips_analyzed_tracks(env: _Env) -> None:
    await _seed_album(env.factory, tracks=2, analyzed=2)

    response = await env.client.post("/api/v1/audio/backfill", headers=HEADERS)

    assert response.status_code == 202
    assert response.json() == {"queued": 0}
    await _wait_until(lambda: bool(env.service.backfill_runs))
    assert env.service.backfill_runs == [[]]
    assert env.service.album_calls == []


@pytest.mark.asyncio
async def test_backfill_force_requeues_analyzed_tracks(env: _Env) -> None:
    await _seed_album(env.factory, tracks=2, analyzed=2)

    response = await env.client.post(
        "/api/v1/audio/backfill", headers=HEADERS, json={"force": True}
    )

    assert response.status_code == 202
    assert response.json() == {"queued": 1}
    await _wait_until(lambda: bool(env.service.album_calls))


@pytest.mark.asyncio
async def test_backfill_running_returns_409(env: _Env) -> None:
    await env.app.state.task_manager.spawn("audio:backfill", _block_forever())

    response = await env.client.post("/api/v1/audio/backfill", headers=HEADERS)

    assert response.status_code == 409
    assert response.json() == {"detail": "Audio backfill already running"}


@pytest.mark.asyncio
async def test_backfill_requires_internal_token(env: _Env) -> None:
    no_token = await env.client.post("/api/v1/audio/backfill")
    assert no_token.status_code == 401

    wrong_token = await env.client.post(
        "/api/v1/audio/backfill", headers={"X-Internal-Token": "nope"}
    )
    assert wrong_token.status_code == 401


# ─── POST /api/v1/requests/{id}/analyze-audio ────────────────────────────────


@pytest.mark.asyncio
async def test_analyze_audio_resets_marker_and_spawns_task(env: _Env) -> None:
    request_id = await _seed_album(env.factory, tracks=2, analyzed=1)

    response = await env.client.post(
        f"/api/v1/requests/{request_id}/analyze-audio", headers=HEADERS
    )

    assert response.status_code == 202
    assert response.json() == {"request_id": request_id, "tracks_queued": 2}
    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, request_id)
    assert row is not None
    mine = [track for track in row.tracks if track.file_path is not None]
    assert len(mine) == 2
    assert all(track.audio_analyzed_at is None for track in mine)
    await _wait_until(lambda: request_id in env.service.album_calls)


@pytest.mark.asyncio
async def test_analyze_audio_unknown_request_returns_404(env: _Env) -> None:
    response = await env.client.post(
        f"/api/v1/requests/{'a' * 32}/analyze-audio", headers=HEADERS
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Request not found"}


@pytest.mark.asyncio
async def test_analyze_audio_running_returns_409(env: _Env) -> None:
    request_id = await _seed_album(env.factory, tracks=1)
    await env.app.state.task_manager.spawn(f"audio:{request_id}", _block_forever())

    response = await env.client.post(
        f"/api/v1/requests/{request_id}/analyze-audio", headers=HEADERS
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Audio analysis already running for this request"
    }


@pytest.mark.asyncio
async def test_analyze_audio_requires_internal_token(env: _Env) -> None:
    response = await env.client.post(f"/api/v1/requests/{'a' * 32}/analyze-audio")
    assert response.status_code == 401


# ─── Backfill run semantics (real AudioService, mocked per-album step) ───────


@pytest.mark.asyncio
async def test_backfill_run_processes_groups_sequentially(env: _Env) -> None:
    """The real run_backfill walks the groups in order, one at a time."""
    service = AudioService(
        session_factory=env.factory,
        repository_module=repository,
        analyzer=None,
        tagger=None,
        gapless=None,
        rescan=None,
        settings=get_settings(),
    )
    attempted: list[str] = []

    async def fake_process(request_id: str, *, announce: bool) -> None:
        assert not announce
        attempted.append(request_id)

    service.process_album_audio = fake_process  # type: ignore[method-assign]

    await service.run_backfill(["a", "b", "c"])

    assert attempted == ["a", "b", "c"]


@pytest.mark.asyncio
async def test_backfill_run_isolates_failing_groups(env: _Env) -> None:
    """One broken album never stops the run — the remaining groups complete."""
    service = AudioService(
        session_factory=env.factory,
        repository_module=repository,
        analyzer=None,
        tagger=None,
        gapless=None,
        rescan=None,
        settings=get_settings(),
    )
    attempted: list[str] = []

    async def fake_process(request_id: str, *, announce: bool) -> None:
        assert not announce
        attempted.append(request_id)
        if request_id == "bad":
            raise RuntimeError("boom")

    service.process_album_audio = fake_process  # type: ignore[method-assign]

    await service.run_backfill(["a", "bad", "c"])

    assert attempted == ["a", "bad", "c"]
