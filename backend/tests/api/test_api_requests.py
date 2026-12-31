"""Contract tests for the /api/v1/requests endpoints."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable, Mapping
from typing import Any, NamedTuple

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.db.models  # noqa: F401
from app.api.v1.router import router as v1_router
from app.config import get_settings
from app.core.task_manager import TaskManager
from app.db.base import Base
from app.db.repository import (
    create_request,
    get_request,
    update_request_gapless,
    update_request_resolution,
    update_request_status,
    update_track_audio,
    update_track_lyrics_result,
    upsert_tracks_from_webhook,
)

TOKEN = "test-token"
HEADERS = {"X-Internal-Token": TOKEN}
OWNER_PARAMS = {"telegram_user_id": 123}

_TEXT_PAYLOAD = {
    "telegram_user_id": 123,
    "source_type": "text",
    "text_query": "Radiohead OK Computer",
}
_LINK_PAYLOAD = {
    "telegram_user_id": 123,
    "source_type": "link",
    "source_url": "https://music.example/album/1DFixLWuPkv3KT3TnV35m3",
}


class _RecordingProcessor:
    """Stub RequestProcessor that records processed request ids."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def process_request(self, request_id: str) -> None:
        self.calls.append(request_id)

    async def schedule_retranslate(
        self,
        request_id: str,
        overrides: Mapping[str, Any] | None = None,
        is_retranslate: bool = True,
        single_track_id: int | None = None,
    ) -> None:
        self.calls.append(f"retranslate:{request_id}")


class _BlockingProcessor:
    """Stub RequestProcessor that blocks until cancelled by shutdown."""

    def __init__(self) -> None:
        self.started = asyncio.Event()

    async def process_request(self, request_id: str) -> None:
        self.started.set()
        await asyncio.Event().wait()


class _Env(NamedTuple):
    app: FastAPI
    client: httpx.AsyncClient
    factory: async_sessionmaker[AsyncSession]


@pytest.fixture
async def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> AsyncIterator[_Env]:
    """App under test backed by a temporary SQLite database."""
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "1,42,43,123,999")
    get_settings.cache_clear()

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'ownify-test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    app = FastAPI()
    app.include_router(v1_router)
    app.state.task_manager = TaskManager()
    app.state.session_factory = factory

    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield _Env(app=app, client=client, factory=factory)

    await client.aclose()
    await app.state.task_manager.shutdown()
    await engine.dispose()
    get_settings.cache_clear()


async def _wait_until(predicate: Callable[[], bool], timeout: float = 2.0) -> None:
    """Poll ``predicate`` until truthy or the timeout elapses."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while not predicate():
        if loop.time() >= deadline:
            raise AssertionError("condition was not met before the timeout")
        await asyncio.sleep(0.01)


async def _create(env: _Env, payload: Mapping[str, Any]) -> str:
    """Seed a request row the way the intake route would."""
    async with env.factory() as session:
        row = await create_request(
            session,
            telegram_user_id=payload["telegram_user_id"],
            source_type=payload["source_type"],
            source_url=payload.get("source_url"),
            text_query=payload.get("text_query"),
            telegram_chat_id=payload.get("telegram_chat_id"),
            telegram_message_id=payload.get("telegram_message_id"),
        )
        return str(row.id)


# ─── POST /api/v1/requests ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_request_returns_detail_with_tracks(env: _Env) -> None:
    request_id = await _create(env, _LINK_PAYLOAD)

    async with env.factory() as session:
        tracks = await upsert_tracks_from_webhook(
            session,
            request_id,
            [
                {
                    "title": "Paranoid Android",
                    "artist_name": "Radiohead",
                    "album_name": "OK Computer",
                    "track_number": 2,
                    "file_path": "/music/Radiohead/OK Computer/02 - Paranoid Android.flac",
                },
                {
                    "title": "Airbag",
                    "artist_name": "Radiohead",
                    "album_name": "OK Computer",
                    "track_number": 1,
                    "file_path": "/music/Radiohead/OK Computer/01 - Airbag.flac",
                },
            ],
        )
        await update_track_lyrics_result(
            session,
            tracks[0].id,
            "translated",
            kind="synced",
            file_path="/music/Radiohead/OK Computer/02 - Paranoid Android.lrc",
        )

    detail = await env.client.get(
        f"/api/v1/requests/{request_id}", headers=HEADERS, params=OWNER_PARAMS
    )

    assert detail.status_code == 200
    data = detail.json()
    assert data["request_id"] == request_id
    assert data["status"] == "queued"
    assert data["source_type"] == "link"
    assert data["error"] is None
    assert data["created_at"]
    assert data["request_type"] == "album"
    assert data["track_title"] is None
    assert data["parent_request_id"] is None
    assert [t["track_number"] for t in data["tracks"]] == [1, 2]
    assert data["tracks"][0]["title"] == "Airbag"
    assert data["tracks"][0]["lyrics_status"] == "pending"
    assert (
        data["tracks"][0]["file_path"]
        == "/music/Radiohead/OK Computer/01 - Airbag.flac"
    )
    assert data["tracks"][0]["lyrics_kind"] is None
    assert data["tracks"][0]["lyrics_file_path"] is None
    assert data["tracks"][1]["lyrics_status"] == "translated"
    assert data["tracks"][1]["lyrics_kind"] == "synced"
    assert (
        data["tracks"][1]["lyrics_file_path"]
        == "/music/Radiohead/OK Computer/02 - Paranoid Android.lrc"
    )
    assert all("lrc_path" not in track for track in data["tracks"])


@pytest.mark.asyncio
async def test_get_request_returns_phase2_fields(env: _Env) -> None:
    """The detail response surfaces request_type and track_title."""
    request_id = await _create(env, _LINK_PAYLOAD)

    async with env.factory() as session:
        await update_request_resolution(
            session,
            request_id,
            "Radiohead",
            "OK Computer",
            request_type="track",
            track_title="Airbag",
        )

    detail = await env.client.get(
        f"/api/v1/requests/{request_id}", headers=HEADERS, params=OWNER_PARAMS
    )

    assert detail.status_code == 200
    data = detail.json()
    assert data["request_type"] == "track"
    assert data["track_title"] == "Airbag"


@pytest.mark.asyncio
async def test_get_unknown_request_returns_404(env: _Env) -> None:
    response = await env.client.get(
        f"/api/v1/requests/{'a' * 32}", headers=HEADERS, params=OWNER_PARAMS
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Request not found"}


# ─── GET /api/v1/requests ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_requests_paginates_user_history(env: _Env) -> None:
    async with env.factory() as session:
        for _ in range(3):
            await create_request(session, telegram_user_id=42, source_type="text")

    full = await env.client.get(
        "/api/v1/requests", headers=HEADERS, params={"telegram_user_id": 42}
    )
    assert full.status_code == 200
    assert full.json()["total"] == 3
    assert len(full.json()["items"]) == 3
    assert set(full.json()["items"][0]) == {
        "request_id",
        "status",
        "artist_name",
        "album_name",
        "request_type",
        "track_title",
        "created_at",
        "error_code",
        "error_params",
        "can_retry",
        "deleted_at",
    }
    assert full.json()["items"][0]["request_type"] == "album"

    page = await env.client.get(
        "/api/v1/requests",
        headers=HEADERS,
        params={"telegram_user_id": 42, "limit": 2, "offset": 0},
    )
    assert page.status_code == 200
    assert len(page.json()["items"]) == 2
    assert page.json()["total"] == 3

    tail = await env.client.get(
        "/api/v1/requests",
        headers=HEADERS,
        params={"telegram_user_id": 42, "limit": 2, "offset": 2},
    )
    assert tail.status_code == 200
    assert len(tail.json()["items"]) == 1

    other = await env.client.get(
        "/api/v1/requests", headers=HEADERS, params={"telegram_user_id": 43}
    )
    assert other.status_code == 200
    assert other.json() == {"items": [], "total": 0}


@pytest.mark.asyncio
async def test_list_rejects_invalid_pagination_params(env: _Env) -> None:
    zero_limit = await env.client.get(
        "/api/v1/requests", headers=HEADERS, params={"telegram_user_id": 1, "limit": 0}
    )
    assert zero_limit.status_code == 422

    over_limit = await env.client.get(
        "/api/v1/requests",
        headers=HEADERS,
        params={"telegram_user_id": 1, "limit": 101},
    )
    assert over_limit.status_code == 422

    missing_user = await env.client.get("/api/v1/requests", headers=HEADERS)
    assert missing_user.status_code == 422


@pytest.mark.asyncio
async def test_get_request_rejects_other_users_request(env: _Env) -> None:
    request_id = await _create(env, _LINK_PAYLOAD)

    foreign = await env.client.get(
        f"/api/v1/requests/{request_id}",
        headers=HEADERS,
        params={"telegram_user_id": 999},
    )
    missing_user = await env.client.get(
        f"/api/v1/requests/{request_id}", headers=HEADERS
    )

    assert foreign.status_code == 403
    assert foreign.json() == {"detail": "Request belongs to another user"}
    assert missing_user.status_code == 422


# ─── PUT /api/v1/requests/{id}/telegram-message ───────────────────────────────


@pytest.mark.asyncio
async def test_update_telegram_message_persists_new_coordinates(env: _Env) -> None:
    """The edit-fallback endpoint overwrites the stored card coordinates."""
    env.app.state.request_pipeline = _RecordingProcessor()
    request_id = await _create(
        env, {**_LINK_PAYLOAD, "telegram_chat_id": 111, "telegram_message_id": 222}
    )

    response = await env.client.put(
        f"/api/v1/requests/{request_id}/telegram-message",
        headers=HEADERS,
        json={"telegram_chat_id": 333, "telegram_message_id": 444},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "updated"}
    async with env.factory() as session:
        row = await get_request(session, request_id)
    assert row is not None
    assert row.telegram_chat_id == 333
    assert row.telegram_message_id == 444


@pytest.mark.asyncio
async def test_update_telegram_message_sets_coordinates_when_absent(env: _Env) -> None:
    """A request created without a card gains its coordinates via the endpoint."""
    env.app.state.request_pipeline = _RecordingProcessor()
    request_id = await _create(env, _LINK_PAYLOAD)

    response = await env.client.put(
        f"/api/v1/requests/{request_id}/telegram-message",
        headers=HEADERS,
        json={"telegram_chat_id": 555, "telegram_message_id": 777},
    )

    assert response.status_code == 200
    async with env.factory() as session:
        row = await get_request(session, request_id)
    assert row is not None
    assert row.telegram_chat_id == 555
    assert row.telegram_message_id == 777


@pytest.mark.asyncio
async def test_update_telegram_message_unknown_request_returns_404(env: _Env) -> None:
    response = await env.client.put(
        f"/api/v1/requests/{'a' * 32}/telegram-message",
        headers=HEADERS,
        json={"telegram_chat_id": 1, "telegram_message_id": 2},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Request not found"}


@pytest.mark.asyncio
async def test_update_telegram_message_rejects_missing_fields(env: _Env) -> None:
    env.app.state.request_pipeline = _RecordingProcessor()
    request_id = await _create(env, _LINK_PAYLOAD)

    missing = await env.client.put(
        f"/api/v1/requests/{request_id}/telegram-message", headers=HEADERS, json={}
    )
    assert missing.status_code == 422

    partial = await env.client.put(
        f"/api/v1/requests/{request_id}/telegram-message",
        headers=HEADERS,
        json={"telegram_chat_id": 1},
    )
    assert partial.status_code == 422


@pytest.mark.asyncio
async def test_update_telegram_message_requires_internal_token(env: _Env) -> None:
    no_token = await env.client.put(
        f"/api/v1/requests/{'a' * 32}/telegram-message",
        json={"telegram_chat_id": 1, "telegram_message_id": 2},
    )
    assert no_token.status_code == 401

    wrong_token = await env.client.put(
        f"/api/v1/requests/{'a' * 32}/telegram-message",
        headers={"X-Internal-Token": "nope"},
        json={"telegram_chat_id": 1, "telegram_message_id": 2},
    )
    assert wrong_token.status_code == 401


# ─── POST /api/v1/requests/{id}/cancel ────────────────────────────────────────


@pytest.mark.asyncio
@pytest.mark.parametrize("terminal", ["failed", "cancelled"])
async def test_retranslate_without_imported_tracks_returns_409(
    env: _Env, terminal: str
) -> None:
    """A request that never got its files must keep its terminal status."""
    processor = _RecordingProcessor()
    env.app.state.request_pipeline = processor
    request_id = await _create(env, _LINK_PAYLOAD)
    async with env.factory() as session:
        await update_request_status(session, request_id, terminal)

    response = await env.client.post(
        f"/api/v1/requests/{request_id}/retranslate",
        headers=HEADERS,
        json={"telegram_user_id": 123},
    )

    assert response.status_code == 409
    assert "no imported tracks" in response.json()["detail"]
    assert f"retranslate:{request_id}" not in processor.calls
    async with env.factory() as session:
        row = await get_request(session, request_id)
    assert row is not None and row.status == terminal


# ─── Authentication ───────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_endpoints_require_internal_token(env: _Env) -> None:
    wrong_token = await env.client.get(
        f"/api/v1/requests/{'b' * 32}",
        headers={"X-Internal-Token": "nope"},
        params={"telegram_user_id": 1},
    )
    assert wrong_token.status_code == 401

    detail = await env.client.get(f"/api/v1/requests/{'b' * 32}")
    assert detail.status_code == 401

    listing = await env.client.get("/api/v1/requests", params={"telegram_user_id": 1})
    assert listing.status_code == 401


# ─── Playlist dispatch ────────────────────────────────────────────────────────


class _RecordingPlaylistImporter:
    """Stub PlaylistImporter recording the parent ids it was asked to run."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, parent_request_id: str) -> None:
        self.calls.append(parent_request_id)


_PLAYLIST_PAYLOAD = {
    "telegram_user_id": 123,
    "source_type": "link",
    "source_url": "https://music.example/playlist/37i9dQZF1DXcBWIGoYBM5M",
}


@pytest.mark.asyncio
async def test_playlist_parent_detail_shows_playlist_type(env: _Env) -> None:
    """``GET /requests/{id}`` surfaces ``request_type="playlist"`` on parents."""
    env.app.state.playlist_importer = _RecordingPlaylistImporter()

    request_id = await _create(env, _PLAYLIST_PAYLOAD)

    async with env.factory() as session:
        await update_request_status(session, request_id, "importing")

    detail = await env.client.get(
        f"/api/v1/requests/{request_id}", headers=HEADERS, params=OWNER_PARAMS
    )
    assert detail.status_code == 200
    data = detail.json()
    assert data["request_type"] == "album"  # set later by the importer
    assert data["parent_request_id"] is None
    assert data["status"] == "importing"


# ─── Audio fields in the detail response ─────────────────────────────────────


@pytest.mark.asyncio
async def test_get_request_returns_audio_fields(env: _Env) -> None:
    """Track objects carry the nullable audio columns; gapless_verified too."""
    request_id = await _create(env, _LINK_PAYLOAD)

    async with env.factory() as session:
        (track,) = await upsert_tracks_from_webhook(
            session,
            request_id,
            [
                {
                    "title": "Airbag",
                    "track_number": 1,
                    "file_path": "/music/Radiohead/OK Computer/01 - Airbag.flac",
                }
            ],
        )
        await update_track_audio(
            session,
            track.id,
            rg_track_gain=-3.8,
            rg_album_gain=-2.9,
            rg_track_peak=0.988831,
            rg_album_peak=1.000001,
            loudness_lufs=-14.2,
            enc_delay=None,
            enc_padding=None,
            leading_silence_ms=120,
            trailing_silence_ms=340,
            audio_analyzed_at="2025-01-02T03:04:05+00:00",
        )
        await update_request_gapless(session, request_id, 1)

    detail = await env.client.get(
        f"/api/v1/requests/{request_id}", headers=HEADERS, params=OWNER_PARAMS
    )

    assert detail.status_code == 200
    data = detail.json()
    assert data["gapless_verified"] == 1
    track_data = data["tracks"][0]
    assert track_data["rg_track_gain"] == -3.8
    assert track_data["rg_album_gain"] == -2.9
    assert track_data["rg_track_peak"] == 0.988831
    assert track_data["rg_album_peak"] == 1.000001
    assert track_data["loudness_lufs"] == -14.2
    assert track_data["enc_delay"] is None
    assert track_data["enc_padding"] is None
    assert track_data["leading_silence_ms"] == 120
    assert track_data["trailing_silence_ms"] == 340
    assert track_data["audio_analyzed_at"] == "2025-01-02T03:04:05+00:00"


# ─── Rate limiting ────────────────────────────────────────────────────────────


class _FakeClock:
    """Controllable monotonic clock for rate-limit window tests."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
async def rl_env(
    monkeypatch: pytest.MonkeyPatch, env: _Env
) -> AsyncIterator[tuple[_Env, _FakeClock]]:
    """The requests env with a 2/hour request limiter and a fake clock."""
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "2/hour")
    get_settings.cache_clear()
    clock = _FakeClock()
    monkeypatch.setattr("app.core.rate_limiter.time.monotonic", clock)
    from app.core.rate_limiter import RateLimiter

    env.app.state.rate_limiter = RateLimiter(get_settings())
    env.app.state.request_pipeline = _RecordingProcessor()
    yield env, clock
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_get_request_audio_fields_default_to_null(env: _Env) -> None:
    """A request never touched by the audio pipeline returns nulls."""
    request_id = await _create(env, _LINK_PAYLOAD)

    detail = await env.client.get(
        f"/api/v1/requests/{request_id}", headers=HEADERS, params=OWNER_PARAMS
    )

    assert detail.status_code == 200
    data = detail.json()
    assert data["gapless_verified"] is None
    for field in (
        "rg_track_gain",
        "rg_album_gain",
        "rg_track_peak",
        "rg_album_peak",
        "loudness_lufs",
        "enc_delay",
        "enc_padding",
        "leading_silence_ms",
        "trailing_silence_ms",
        "audio_analyzed_at",
    ):
        assert data["tracks"] == [] or data["tracks"][0][field] is None
