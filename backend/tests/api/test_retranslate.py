"""Tests for POST /api/v1/requests/{id}/retranslate and its collaborators."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.db.models  # noqa: F401
from app.api.v1.router import router as v1_router
from app.config import get_settings
from app.core.task_manager import TaskManager
from app.db import repository
from app.db.base import Base
from app.pipeline.request_pipeline import RequestPipeline

TOKEN = "test-token"
HEADERS = {"X-Internal-Token": TOKEN}

_URL = "/api/v1/requests/{request_id}/retranslate"

OWNER_ID = 7
OTHER_USER_ID = 8
OWNER_BODY: dict[str, Any] = {"telegram_user_id": OWNER_ID}

# kind written alongside each lyrics status when seeding rows
_KINDS: dict[str, str] = {"translated": "synced", "failed": "plain"}


class _RecordingProcessor:
    """Stub RequestProcessor capturing retranslate scheduling calls."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Mapping[str, str] | None, bool]] = []
        self.single_track_ids: list[int | None] = []

    async def schedule_retranslate(
        self,
        request_id: str,
        overrides: Mapping[str, str] | None = None,
        is_retranslate: bool = True,
        single_track_id: int | None = None,
    ) -> None:
        self.calls.append(
            (request_id, dict(overrides) if overrides else None, is_retranslate)
        )
        self.single_track_ids.append(single_track_id)


class _RecordingLyricsService:
    """Stub LyricsService capturing pipeline invocations."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Mapping[str, Any] | None, bool]] = []
        self.single_track_ids: list[int | None] = []

    async def process_album_lyrics(
        self,
        request_id: str,
        overrides: Mapping[str, Any] | None = None,
        is_retranslate: bool = False,
        single_track_id: int | None = None,
    ) -> None:
        self.calls.append(
            (request_id, dict(overrides) if overrides else None, is_retranslate)
        )
        self.single_track_ids.append(single_track_id)


class _Seed(NamedTuple):
    request_id: str
    files: dict[int, str]
    statuses: dict[int, str]


class _Env(NamedTuple):
    app: FastAPI
    client: httpx.AsyncClient
    factory: async_sessionmaker[AsyncSession]
    processor: _RecordingProcessor
    task_manager: TaskManager


@pytest.fixture
async def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> AsyncIterator[_Env]:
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
    processor = _RecordingProcessor()
    app.state.task_manager = task_manager
    app.state.session_factory = factory
    app.state.request_pipeline = processor

    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield _Env(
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


async def _seed_request(
    factory: async_sessionmaker[AsyncSession],
    tmp_path: Any,
    statuses: list[str],
    *,
    request_status: str = "completed",
) -> _Seed:
    """Create a request whose tracks carry the given lyrics statuses.

    Tracks whose status implies a written lyrics file (``translated`` /
    ``failed``) also get a real temporary file on disk.
    """
    async with factory() as session:
        row = await repository.create_request(
            session,
            telegram_user_id=OWNER_ID,
            source_type="text",
            text_query="Radiohead OK Computer",
        )
        request_id = row.id
        tracks = await repository.upsert_tracks_from_webhook(
            session,
            request_id,
            [
                {
                    "title": f"Track {index}",
                    "artist_name": "Radiohead",
                    "album_name": "OK Computer",
                    "track_number": index,
                    "file_path": f"/music/Radiohead/OK Computer/{index:02d} - Track {index}.flac",
                }
                for index in range(1, len(statuses) + 1)
            ],
        )
        files: dict[int, str] = {}
        statuses_by_id: dict[int, str] = {}
        for track, lyrics_status in zip(tracks, statuses, strict=False):
            statuses_by_id[track.id] = lyrics_status
            lyrics_path: str | None = None
            if lyrics_status in _KINDS:
                lyrics_path = str(Path(tmp_path) / f"{track.id}.lrc")
                Path(lyrics_path).write_text("[00:01.00] hello", encoding="utf-8")
                files[track.id] = lyrics_path
            await repository.update_track_lyrics_result(
                session,
                track.id,
                lyrics_status,
                kind=_KINDS.get(lyrics_status),
                file_path=lyrics_path,
            )
        await repository.update_request_status(session, request_id, request_status)
    return _Seed(request_id=request_id, files=files, statuses=statuses_by_id)


def _track_id_with(seed: _Seed, lyrics_status: str) -> int:
    """Return the first seeded track id carrying ``lyrics_status``."""
    return next(tid for tid, value in seed.statuses.items() if value == lyrics_status)


async def _wait_until(predicate: Callable[[], bool], timeout: float = 2.0) -> None:
    """Poll ``predicate`` until truthy or the timeout elapses."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while not predicate():
        if loop.time() >= deadline:
            raise AssertionError("condition was not met before the timeout")
        await asyncio.sleep(0.01)


# ─── POST /api/v1/requests/{id}/retranslate ──────────────────────────────────


@pytest.mark.asyncio
async def test_retranslate_selective_returns_202_and_resets(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(
        env.factory, tmp_path, ["translated", "not_found", "failed", "pending"]
    )
    translated_file = seed.files[_track_id_with(seed, "translated")]
    failed_file = seed.files[_track_id_with(seed, "failed")]

    response = await env.client.post(
        _URL.format(request_id=seed.request_id), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 202
    assert response.json() == {
        "request_id": seed.request_id,
        "status": "processing_lyrics",
        "reprocessed_tracks": 3,
        "skipped_tracks": 1,
        "edited_tracks": 0,
    }

    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    assert row.status == "processing_lyrics"
    by_number = {track.track_number: track for track in row.tracks}

    assert by_number[1].lyrics_status == "translated"
    assert by_number[1].lyrics_kind == "synced"
    assert by_number[1].lyrics_file_path == translated_file
    assert Path(translated_file).exists()

    for number in (2, 3, 4):
        assert by_number[number].lyrics_status == "pending"
        assert by_number[number].lyrics_kind is None
        assert by_number[number].lyrics_file_path is None

    assert not Path(failed_file).exists()
    assert env.processor.calls == [(seed.request_id, None, True)]
    # an album-wide retranslate never marks a single track
    assert env.processor.single_track_ids == [None]


@pytest.mark.asyncio
async def test_retranslate_force_resets_all_and_deletes_files(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(
        env.factory, tmp_path, ["translated", "translated", "failed"]
    )

    response = await env.client.post(
        _URL.format(request_id=seed.request_id),
        headers=HEADERS,
        json={**OWNER_BODY, "force": True},
    )

    assert response.status_code == 202
    body = response.json()
    assert body["reprocessed_tracks"] == 3
    assert body["skipped_tracks"] == 0
    assert body["status"] == "processing_lyrics"

    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    assert row.status == "processing_lyrics"
    assert all(track.lyrics_status == "pending" for track in row.tracks)
    assert all(track.lyrics_kind is None for track in row.tracks)
    assert all(track.lyrics_file_path is None for track in row.tracks)
    assert all(not Path(path).exists() for path in seed.files.values())
    assert env.processor.calls == [(seed.request_id, None, True)]


@pytest.mark.asyncio
async def test_retranslate_minimal_body_uses_defaults(env: _Env, tmp_path: Any) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated"])

    response = await env.client.post(
        _URL.format(request_id=seed.request_id), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 202
    body = response.json()
    assert body["reprocessed_tracks"] == 0
    assert body["skipped_tracks"] == 1
    assert env.processor.calls == [(seed.request_id, None, True)]


@pytest.mark.asyncio
async def test_retranslate_unknown_request_returns_404(env: _Env) -> None:
    response = await env.client.post(
        _URL.format(request_id="a" * 32), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Request not found"}
    assert env.processor.calls == []


@pytest.mark.parametrize(
    "request_status",
    [
        "queued",
        "resolving",
        "searching",
        "importing",
        "imported",
        "processing_lyrics",
    ],
)
@pytest.mark.asyncio
async def test_retranslate_rejects_non_terminal_states(
    env: _Env, tmp_path: Any, request_status: str
) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated"])
    async with env.factory() as session:
        await repository.update_request_status(session, seed.request_id, request_status)
    track_id = _track_id_with(seed, "translated")

    response = await env.client.post(
        _URL.format(request_id=seed.request_id),
        headers=HEADERS,
        json={**OWNER_BODY, "force": True},
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": f"Cannot retranslate: request is in state '{request_status}'"
    }
    assert env.processor.calls == []

    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    assert row.status == request_status
    track = next(t for t in row.tracks if t.id == track_id)
    assert track.lyrics_status == "translated"
    assert Path(seed.files[track_id]).exists()


@pytest.mark.asyncio
async def test_retranslate_rejects_when_pipeline_already_running(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated"])
    track_id = _track_id_with(seed, "translated")

    async def _block() -> None:
        await asyncio.Event().wait()

    await env.task_manager.spawn(f"lyrics:{seed.request_id}", _block())
    assert env.task_manager.is_running(f"lyrics:{seed.request_id}")

    response = await env.client.post(
        _URL.format(request_id=seed.request_id),
        headers=HEADERS,
        json={**OWNER_BODY, "force": True},
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Lyrics pipeline already running for this request"
    }
    assert env.processor.calls == []

    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    assert row.status == "completed"
    track = next(t for t in row.tracks if t.id == track_id)
    assert track.lyrics_status == "translated"

    env.task_manager.cancel(f"lyrics:{seed.request_id}")


@pytest.mark.asyncio
async def test_retranslate_rejects_invalid_mode(env: _Env, tmp_path: Any) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated"])

    response = await env.client.post(
        _URL.format(request_id=seed.request_id),
        headers=HEADERS,
        json={**OWNER_BODY, "mode": "chatty"},
    )

    assert response.status_code == 422
    assert env.processor.calls == []


@pytest.mark.parametrize("language", ["", "   ", "x" * 11])
@pytest.mark.asyncio
async def test_retranslate_rejects_invalid_language(
    env: _Env, tmp_path: Any, language: str
) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated"])

    response = await env.client.post(
        _URL.format(request_id=seed.request_id),
        headers=HEADERS,
        json={**OWNER_BODY, "target_language": language},
    )

    assert response.status_code == 422
    assert env.processor.calls == []


@pytest.mark.asyncio
async def test_retranslate_forwards_normalised_overrides(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated"])

    response = await env.client.post(
        _URL.format(request_id=seed.request_id),
        headers=HEADERS,
        json={**OWNER_BODY, "target_language": " en ", "mode": "bilingual"},
    )

    assert response.status_code == 202
    assert env.processor.calls == [
        (seed.request_id, {"target_language": "en", "mode": "bilingual"}, True)
    ]


@pytest.mark.asyncio
async def test_retranslate_requires_internal_token(env: _Env, tmp_path: Any) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated"])

    no_token = await env.client.post(_URL.format(request_id=seed.request_id))
    assert no_token.status_code == 401

    wrong_token = await env.client.post(
        _URL.format(request_id=seed.request_id), headers={"X-Internal-Token": "nope"}
    )
    assert wrong_token.status_code == 401
    assert env.processor.calls == []


@pytest.mark.asyncio
async def test_retranslate_rejects_other_users_request(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated", "failed"])

    response = await env.client.post(
        _URL.format(request_id=seed.request_id),
        headers=HEADERS,
        json={"telegram_user_id": OTHER_USER_ID, "force": True},
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Request belongs to another user"}
    assert env.processor.calls == []

    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    assert row.status == "completed"
    assert {track.lyrics_status for track in row.tracks} == {"translated", "failed"}
    assert all(Path(path).exists() for path in seed.files.values())


@pytest.mark.asyncio
async def test_retranslate_requires_acting_user(env: _Env, tmp_path: Any) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated"])

    no_body = await env.client.post(
        _URL.format(request_id=seed.request_id), headers=HEADERS
    )
    no_user = await env.client.post(
        _URL.format(request_id=seed.request_id), headers=HEADERS, json={"force": True}
    )

    assert no_body.status_code == 422
    assert no_user.status_code == 422
    assert env.processor.calls == []


# ─── repository.reset_tracks_for_retranslate ─────────────────────────────────


@pytest.mark.asyncio
async def test_reset_tracks_selective_counts(env: _Env, tmp_path: Any) -> None:
    seed = await _seed_request(
        env.factory,
        tmp_path,
        ["pending", "not_found", "failed", "translated", "translated"],
    )

    async with env.factory() as session:
        reset = await repository.reset_tracks_for_retranslate(
            session, seed.request_id, force=False
        )

    assert (reset.reprocessed, reset.skipped) == (3, 2)


@pytest.mark.asyncio
async def test_reset_tracks_force_counts(env: _Env, tmp_path: Any) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["pending", "translated"])

    async with env.factory() as session:
        reset = await repository.reset_tracks_for_retranslate(
            session, seed.request_id, force=True
        )

    assert (reset.reprocessed, reset.skipped) == (2, 0)


@pytest.mark.asyncio
async def test_reset_tracks_leaves_translated_untouched(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated", "failed"])
    translated_id = _track_id_with(seed, "translated")

    async with env.factory() as session:
        await repository.reset_tracks_for_retranslate(
            session, seed.request_id, force=False
        )
        row = await repository.get_request_with_tracks(session, seed.request_id)

    assert row is not None
    track = next(t for t in row.tracks if t.id == translated_id)
    assert track.lyrics_status == "translated"
    assert track.lyrics_kind == "synced"
    assert track.lyrics_file_path == seed.files[translated_id]
    assert Path(seed.files[translated_id]).exists()


# ─── RequestPipeline.schedule_retranslate ───────────────────────────────────


@pytest.mark.asyncio
async def test_processor_schedule_retranslate_spawns_named_task(env: _Env) -> None:
    service = _RecordingLyricsService()
    processor = RequestPipeline(
        env.factory, task_manager=env.task_manager, lyrics_service=service
    )

    await processor.schedule_retranslate("abc123", {"mode": "bilingual"}, True)

    await _wait_until(lambda: bool(service.calls))
    assert service.calls == [("abc123", {"mode": "bilingual"}, True)]
    assert service.single_track_ids == [None]
    assert not env.task_manager.is_running("lyrics:abc123")


@pytest.mark.asyncio
async def test_processor_forwards_single_track_id_to_pipeline(env: _Env) -> None:
    """A single-track retry reaches the pipeline so it reports that track."""
    service = _RecordingLyricsService()
    processor = RequestPipeline(
        env.factory, task_manager=env.task_manager, lyrics_service=service
    )

    await processor.schedule_retranslate("abc123", None, True, single_track_id=42)

    await _wait_until(lambda: bool(service.calls))
    assert service.single_track_ids == [42]


@pytest.mark.asyncio
async def test_processor_schedule_retranslate_without_wiring_is_noop(env: _Env) -> None:
    processor = RequestPipeline(env.factory, task_manager=None, lyrics_service=None)

    await processor.schedule_retranslate("abc123", None, True)

    assert not env.task_manager.is_running("lyrics:abc123")


# ─── Atomic claim: a stale snapshot or a double tap never runs twice ─────────


@pytest.mark.asyncio
async def test_retranslate_lost_claim_returns_409_and_resets_nothing(
    env: _Env, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Another re-run claims the request after the snapshot check passed."""
    seed = await _seed_request(env.factory, tmp_path, ["failed"])
    failed_file = seed.files[_track_id_with(seed, "failed")]
    original_count = repository.count_tracks_with_files

    async def _count_then_claim(session: Any, request_id: str) -> int:
        count = await original_count(session, request_id)
        async with env.factory() as other:
            await repository.update_request_status(
                other, request_id, "processing_lyrics"
            )
        return count

    monkeypatch.setattr(repository, "count_tracks_with_files", _count_then_claim)

    response = await env.client.post(
        _URL.format(request_id=seed.request_id), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 409
    assert "already running" in response.json()["detail"]
    assert Path(failed_file).exists()
    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    assert row.tracks[0].lyrics_status == "failed"
    assert env.processor.calls == []


@pytest.mark.asyncio
async def test_retranslate_double_tap_runs_once(env: _Env, tmp_path: Any) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["failed", "not_found"])
    url = _URL.format(request_id=seed.request_id)

    responses = await asyncio.gather(
        env.client.post(url, headers=HEADERS, json=OWNER_BODY),
        env.client.post(url, headers=HEADERS, json=OWNER_BODY),
    )

    assert sorted(r.status_code for r in responses) == [202, 409]
    assert len(env.processor.calls) == 1


# ─── Files are deleted only after the reset commits ──────────────────────────


@pytest.mark.asyncio
async def test_reset_keeps_files_until_commit_and_failed_commit_keeps_all(
    env: _Env, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError

    seed = await _seed_request(env.factory, tmp_path, ["failed", "translated"])

    async def _busy(*_args: Any, **_kwargs: Any) -> None:
        raise OperationalError("COMMIT", {}, Exception("database is locked"))

    async with env.factory() as session:
        reset = await repository.reset_tracks_for_retranslate(
            session, seed.request_id, force=True
        )
        assert len(reset.stale_files) == 2
        assert all(Path(path).exists() for path in seed.files.values())
        monkeypatch.setattr(session, "commit", _busy)
        with pytest.raises(OperationalError):
            await repository.commit_lyrics_reset(session, reset)

    assert all(Path(path).exists() for path in seed.files.values())
    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    assert {t.lyrics_file_path for t in row.tracks} == set(seed.files.values())


@pytest.mark.asyncio
async def test_committed_reset_deletes_the_old_files(env: _Env, tmp_path: Any) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["failed", "translated"])
    failed_id = _track_id_with(seed, "failed")

    async with env.factory() as session:
        reset = await repository.reset_tracks_for_retranslate(
            session, seed.request_id, force=False
        )
        await repository.commit_lyrics_reset(session, reset)

    assert reset.stale_files == (seed.files[failed_id],)
    assert not Path(seed.files[failed_id]).exists()
    translated_id = _track_id_with(seed, "translated")
    assert Path(seed.files[translated_id]).exists()


@pytest.mark.asyncio
async def test_single_track_reset_keeps_its_file_until_commit(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["failed"])
    track_id = _track_id_with(seed, "failed")

    async with env.factory() as session:
        reset = await repository.reset_track_for_retry(session, track_id)
        assert reset is not None
        assert Path(seed.files[track_id]).exists()
        await session.rollback()

    assert Path(seed.files[track_id]).exists()
    async with env.factory() as session:
        reset = await repository.reset_track_for_retry(session, track_id)
        assert reset is not None
        await repository.commit_lyrics_reset(session, reset)
    assert not Path(seed.files[track_id]).exists()


# ─── untranslated tracks and the server-wide translation switch ─────────────


def _switch_translation(monkeypatch: pytest.MonkeyPatch, enabled: bool) -> None:
    """Set ``LYRICS_TRANSLATION_ENABLED`` for the app under test."""
    monkeypatch.setenv("LYRICS_TRANSLATION_ENABLED", "true" if enabled else "false")
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_retranslate_selective_resets_untranslated(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(env.factory, tmp_path, ["translated", "untranslated"])

    response = await env.client.post(
        _URL.format(request_id=seed.request_id), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 202
    assert response.json()["reprocessed_tracks"] == 1
    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    statuses = {track.track_number: track.lyrics_status for track in row.tracks}
    assert statuses == {1: "translated", 2: "pending"}


@pytest.mark.asyncio
async def test_retranslate_only_untranslated_with_translation_off_returns_409(
    env: _Env, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _switch_translation(monkeypatch, enabled=False)
    seed = await _seed_request(
        env.factory, tmp_path, ["untranslated", "untranslated", "instrumental"]
    )

    for force in (False, True):
        response = await env.client.post(
            _URL.format(request_id=seed.request_id),
            headers=HEADERS,
            json={**OWNER_BODY, "force": force},
        )
        assert response.status_code == 409
        assert response.json() == {"detail": "Translation is disabled on this server"}

    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    # The claim rolled back with the refusal: nothing changed.
    assert row.status == "completed"
    assert sorted(track.lyrics_status for track in row.tracks) == [
        "instrumental",
        "untranslated",
        "untranslated",
    ]
    assert env.processor.calls == []


@pytest.mark.asyncio
async def test_retranslate_with_translation_off_skips_untranslated_only(
    env: _Env, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _switch_translation(monkeypatch, enabled=False)
    seed = await _seed_request(env.factory, tmp_path, ["untranslated", "not_found"])

    response = await env.client.post(
        _URL.format(request_id=seed.request_id), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 202
    assert response.json()["reprocessed_tracks"] == 1
    assert response.json()["skipped_tracks"] == 1
    async with env.factory() as session:
        row = await repository.get_request_with_tracks(session, seed.request_id)
    assert row is not None
    statuses = {track.track_number: track.lyrics_status for track in row.tracks}
    assert statuses == {1: "untranslated", 2: "pending"}


@pytest.mark.asyncio
async def test_reset_counts_untranslated_kept_by_the_switch(
    env: _Env, tmp_path: Any
) -> None:
    seed = await _seed_request(
        env.factory, tmp_path, ["untranslated", "failed", "translated"]
    )

    async with env.factory() as session:
        reset = await repository.reset_tracks_for_retranslate(
            session, seed.request_id, force=True, translation_enabled=False
        )
        await session.rollback()

    assert (reset.reprocessed, reset.skipped, reset.blocked_untranslated) == (2, 1, 1)
    assert repository.can_retry_track("untranslated")
    assert not repository.can_retry_track(
        "untranslated", force=True, translation_enabled=False
    )


# ─── A playlist parent re-runs its children ──────────────────────────────────


async def _playlist(
    factory: async_sessionmaker[AsyncSession],
    tmp_path: Any,
    children: list[list[str]],
    *,
    parent_status: str = "completed",
) -> tuple[str, list[str]]:
    """A playlist parent of OWNER_ID whose children carry the given statuses."""
    async with factory() as session:
        parent = await repository.create_request(
            session,
            telegram_user_id=OWNER_ID,
            source_type="link",
            source_url="https://music.example/playlist/x",
        )
        await repository.update_request_resolution(
            session, parent.id, "", "Road Trip", request_type="playlist"
        )
        await repository.update_request_status(session, parent.id, parent_status)
    child_ids = []
    for statuses in children:
        seed = await _seed_request(factory, tmp_path, statuses)
        async with factory() as session:
            row = await repository.get_request(session, seed.request_id)
            assert row is not None
            row.parent_request_id = parent.id
            await session.commit()
        child_ids.append(seed.request_id)
    return parent.id, child_ids


async def _status_of(factory: async_sessionmaker[AsyncSession], request_id: str) -> str:
    async with factory() as session:
        row = await repository.get_request(session, request_id)
        assert row is not None
        return row.status


@pytest.mark.asyncio
async def test_playlist_retranslate_reruns_children_with_something_to_do(
    env: _Env, tmp_path: Any
) -> None:
    parent_id, (untranslated, done) = await _playlist(
        env.factory, tmp_path, [["untranslated", "translated"], ["translated"]]
    )

    response = await env.client.post(
        _URL.format(request_id=parent_id),
        headers=HEADERS,
        json={**OWNER_BODY, "target_language": "de"},
    )

    assert response.status_code == 202
    assert response.json() == {
        "request_id": parent_id,
        "status": "processing_lyrics",
        "reprocessed_tracks": 1,
        "skipped_tracks": 2,
        "edited_tracks": 0,
    }
    assert env.processor.calls == [(untranslated, {"target_language": "de"}, True)]
    async with env.factory() as session:
        settings = await repository.get_user_settings(
            session, OWNER_BODY["telegram_user_id"]
        )
    assert settings is not None
    assert settings.recent_languages == ["de"]
    assert await _status_of(env.factory, untranslated) == "processing_lyrics"
    # Nothing to do: the claim was rolled back.
    assert await _status_of(env.factory, done) == "completed"
    assert await _status_of(env.factory, parent_id) == "completed"


@pytest.mark.asyncio
async def test_playlist_retranslate_of_an_unfinished_parent_is_409(
    env: _Env, tmp_path: Any
) -> None:
    parent_id, _ = await _playlist(
        env.factory, tmp_path, [["untranslated"]], parent_status="importing"
    )

    response = await env.client.post(
        _URL.format(request_id=parent_id), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Cannot retranslate: request is in state 'importing'"
    }


@pytest.mark.asyncio
async def test_playlist_retranslate_without_imported_tracks_is_409(
    env: _Env, tmp_path: Any
) -> None:
    parent_id, _ = await _playlist(env.factory, tmp_path, [])

    response = await env.client.post(
        _URL.format(request_id=parent_id), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Cannot retranslate: the request has no imported tracks"
    }


@pytest.mark.asyncio
async def test_playlist_retranslate_with_translation_off_is_409(
    env: _Env, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _switch_translation(monkeypatch, enabled=False)
    parent_id, (child,) = await _playlist(env.factory, tmp_path, [["untranslated"]])

    response = await env.client.post(
        _URL.format(request_id=parent_id), headers=HEADERS, json=OWNER_BODY
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Translation is disabled on this server"}
    assert await _status_of(env.factory, child) == "completed"
    assert env.processor.calls == []
