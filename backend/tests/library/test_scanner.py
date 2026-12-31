"""Library registration: which folders become requests, and how."""

from __future__ import annotations

import asyncio
import os
import subprocess
import time
from collections.abc import AsyncIterator, Mapping
from pathlib import Path
from typing import Any, NamedTuple

import httpx
import mutagen
import pytest
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.notification_contract import check_payload
from tests.request_rows import requests_of

import app.db.models  # noqa: F401
from app.api.deps import verify_tma_user
from app.api.v1.router import router as v1_router
from app.config import Settings, get_settings
from app.core.task_manager import TaskManager
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.base import Base
from app.db.models import Request
from app.library.file_tags import read_file_tags
from app.library.scanner import (
    SCAN_TASK,
    SUMMARY_THRESHOLD,
    LibraryScanner,
    ScanRunningError,
    owner_id,
)
from app.pipeline.request_pipeline import RequestPipeline

OWNER, FRIEND = 7, 8
SETTLE = 120
TOKEN = "scan-token"


def _flac(path: Path, **tags: str) -> Path:
    """A one-second FLAC file with the given tags, aged past the settle time."""
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = [
        arg for key, value in tags.items() for arg in ("-metadata", f"{key}={value}")
    ]
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1:sample_rate=44100",
            *metadata,
            "-c:a",
            "flac",
            str(path),
        ],
        check=True,
    )
    old = time.time() - 3600
    os.utime(path, (old, old))
    return path


class _Notifier:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, dict[str, Any]]] = []

    async def notify(
        self,
        *,
        telegram_user_id: int,
        notification_type: str,
        request_id: str,
        payload: Mapping[str, Any],
        asked: bool = False,
    ) -> None:
        check_payload(notification_type, payload)
        self.sent.append((notification_type, request_id, dict(payload)))


class _Env(NamedTuple):
    music: Path
    factory: async_sessionmaker[AsyncSession]
    scanner: LibraryScanner
    notifier: _Notifier


@pytest.fixture
async def env(tmp_path: Path) -> AsyncIterator[_Env]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'scan.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    music = tmp_path / "music"
    music.mkdir()
    settings = Settings(
        music_dir=str(music),
        library_scan_settle_seconds=SETTLE,
        telegram_allowed_user_ids=f" ,{OWNER},8",
    )
    notifier = _Notifier()
    scanner = LibraryScanner(
        factory,
        settings,
        RequestPipeline(factory),
        notifier,  # type: ignore[arg-type]
    )
    yield _Env(music, factory, scanner, notifier)
    await engine.dispose()


async def _requests(env: _Env) -> list[Any]:
    async with env.factory() as session:
        rows = await requests_of(session, OWNER)
        return [
            await repository.get_request_with_tracks(session, row.id) for row in rows
        ]


def _album(folder: Path, artist: str, album: str, titles: list[str]) -> None:
    for number, title in enumerate(titles, start=1):
        _flac(
            folder / f"{number:02d}.flac",
            artist=artist,
            album_artist=artist,
            album=album,
            title=title,
            track=str(number),
            disc="1",
            ISRC=f"RUA1L0700{number:03d}",
        )


async def test_a_tagged_folder_becomes_an_album_request(env: _Env) -> None:
    _album(env.music / "Kino" / "Blood Type", "Кино", "Группа крови", ["One", "Two"])

    report = await env.scanner.scan(OWNER)

    [request] = await _requests(env)
    assert request.source_type == "library"
    assert request.request_type == "album"
    assert (request.artist_name, request.album_name) == ("Кино", "Группа крови")
    assert request.status == "processing_lyrics"
    assert request.text_query == "Kino/Blood Type"
    assert request.audio_quality == "FLAC 16/44.1"
    tracks = sorted(request.tracks, key=lambda track: track.track_number)
    assert [(t.title, t.track_number, t.disc_number) for t in tracks] == [
        ("One", 1, 1),
        ("Two", 2, 1),
    ]
    assert tracks[0].isrc == "RUA1L0700001"
    assert tracks[0].duration == 1
    assert tracks[0].codec == "flac"
    assert all(track.wanted for track in tracks)
    assert [item.request_id for item in report.registered] == [request.id]
    [(kind, request_id, payload)] = env.notifier.sent
    assert (kind, request_id) == ("library_scan_completed", SCAN_TASK)
    assert payload == {
        "registered": 1,
        "settling": 0,
        "albums": [{"artist_name": "Кино", "album_name": "Группа крови"}],
    }
    # the files stay where they are
    assert sorted(p.name for p in (env.music / "Kino" / "Blood Type").iterdir()) == [
        "01.flac",
        "02.flac",
    ]


async def test_untagged_folders_take_the_folder_names(env: _Env) -> None:
    _flac(env.music / "Artist" / "Album" / "b.flac")
    _flac(env.music / "Artist" / "Album" / "a.flac")

    await env.scanner.scan(OWNER)

    [request] = await _requests(env)
    assert (request.artist_name, request.album_name) == ("Artist", "Album")
    tracks = sorted(request.tracks, key=lambda track: track.track_number)
    assert [(t.title, t.track_number) for t in tracks] == [("a", 1), ("b", 2)]
    # Navidrome reads the names from the files: the empty ones are filled in
    audio = mutagen.File(str(env.music / "Artist" / "Album" / "a.flac"), easy=True)
    assert (audio["artist"], audio["album"], audio["title"]) == (
        ["Artist"],
        ["Album"],
        ["a"],
    )
    assert "tracknumber" not in audio


async def test_one_file_without_an_album_is_a_track(env: _Env) -> None:
    _flac(env.music / "Singles" / "song.flac", artist="Мещера", title="Жатва")

    await env.scanner.scan(OWNER)

    [request] = await _requests(env)
    assert request.request_type == "track"
    assert (request.artist_name, request.album_name) == ("Мещера", None)
    assert request.track_title == "Жатва"


async def test_known_files_and_running_requests_are_skipped(env: _Env) -> None:
    known = _flac(env.music / "Known" / "Album" / "01.flac", album="Known")
    _flac(env.music / "Known" / "Album" / "02.flac", album="Known")
    _flac(env.music / "Busy" / "Track dir" / "01.flac", album="Busy")
    _flac(env.music / "Queued" / "Its Album" / "01.flac", album="Its Album")
    async with env.factory() as session:
        done = await repository.create_request(
            session, OWNER, "text", status="completed"
        )
        await repository.upsert_tracks_from_webhook(
            session, done.id, [{"title": "K", "file_path": str(known)}]
        )
        running = await repository.create_request(
            session, OWNER, "text", status="processing_lyrics"
        )
        await repository.upsert_tracks_from_webhook(
            session,
            running.id,
            [
                {
                    "title": "B",
                    "file_path": str(env.music / "Busy" / "Track dir" / "x.flac"),
                }
            ],
        )
        await repository.create_request(
            session,
            OWNER,
            "text",
            status="importing",
            artist_name="Queued",
            album_name="Its Album",
        )

    report = await env.scanner.scan(OWNER)

    assert report.registered == []
    assert len(await _requests(env)) == 3
    assert env.notifier.sent[0][2]["registered"] == 0


async def test_a_folder_being_copied_waits(env: _Env) -> None:
    _album(env.music / "A" / "Old", "A", "Old", ["x"])
    fresh = _flac(env.music / "A" / "New" / "01.flac", album="New")
    os.utime(fresh, None)  # written just now

    report = await env.scanner.scan(OWNER)

    assert [item.album_name for item in report.registered] == ["Old"]
    assert report.settling == 1
    assert env.notifier.sent[0][2]["settling"] == 1


async def test_a_second_scan_registers_nothing_twice(env: _Env) -> None:
    _album(env.music / "A" / "B", "A", "B", ["x", "y"])
    await env.scanner.scan(OWNER)

    report = await env.scanner.scan(OWNER)

    assert report.registered == []
    assert len(await _requests(env)) == 1


async def test_many_folders_are_silent_with_one_summary(env: _Env) -> None:
    for index in range(SUMMARY_THRESHOLD + 1):
        _album(env.music / "A" / f"Album {index}", "A", f"Album {index}", ["x"])

    await env.scanner.scan(OWNER)

    requests = await _requests(env)
    assert len(requests) == SUMMARY_THRESHOLD + 1
    parents = {request.parent_request_id for request in requests}
    assert len(parents) == 1 and next(iter(parents)).startswith("library-scan:")
    [(_, _, payload)] = env.notifier.sent
    assert payload["registered"] == SUMMARY_THRESHOLD + 1


async def test_few_folders_are_not_silent(env: _Env) -> None:
    for index in range(SUMMARY_THRESHOLD):
        _album(env.music / "A" / f"Album {index}", "A", f"Album {index}", ["x"])

    await env.scanner.scan(OWNER)

    assert {r.parent_request_id for r in await _requests(env)} == {None}


async def test_an_interrupted_registration_starts_over(env: _Env) -> None:
    track = _flac(env.music / "A" / "B" / "01.flac", album="B")
    async with env.factory() as session:
        stale = await repository.create_request(
            session, OWNER, "library", status="importing", album_name="B"
        )
        await repository.upsert_tracks_from_webhook(
            session, stale.id, [{"title": "x", "file_path": str(track)}]
        )

    report = await env.scanner.scan(OWNER)

    [request] = await _requests(env)
    assert request.id != stale.id
    assert [item.request_id for item in report.registered] == [request.id]


async def test_two_scans_at_once(env: _Env) -> None:
    _album(env.music / "A" / "B", "A", "B", ["x"])
    manager = TaskManager()

    assert await env.scanner.start(OWNER, manager) is True
    assert await env.scanner.start(OWNER, manager) is False
    with pytest.raises(ScanRunningError):
        await env.scanner.scan(OWNER)
    while manager.is_running(SCAN_TASK):
        await asyncio.sleep(0.01)

    assert env.scanner.running is False
    assert len(await _requests(env)) == 1
    await manager.shutdown()


async def test_scheduled_scans_report_only_findings(env: _Env) -> None:
    manager = TaskManager()
    settings = Settings(
        music_dir=str(env.music),
        library_scan_interval_hours=0,
        telegram_allowed_user_ids=str(OWNER),
    )
    scanner = LibraryScanner(
        env.factory,
        settings,
        RequestPipeline(env.factory),
        env.notifier,  # type: ignore[arg-type]
    )

    await scanner.run_scheduler(manager)  # interval 0: the start scan only
    while manager.is_running(SCAN_TASK):
        await asyncio.sleep(0.01)

    assert env.notifier.sent == []
    await manager.shutdown()


def test_the_owner_is_the_first_allowed_id() -> None:
    assert owner_id(Settings(telegram_allowed_user_ids=" , 12,5")) == 12
    assert owner_id(Settings(telegram_allowed_user_ids="")) is None


def test_tags_of_a_non_audio_file(tmp_path: Path) -> None:
    junk = tmp_path / "junk.flac"
    junk.write_bytes(b"not audio")

    assert read_file_tags(str(junk)) is None


# ─── API ──────────────────────────────────────────────────────────────────────


class _Api(NamedTuple):
    client: httpx.AsyncClient
    scanner: LibraryScanner
    manager: TaskManager


@pytest.fixture
async def api(env: _Env, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[_Api]:
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", f"{OWNER},{FRIEND}")
    get_settings.cache_clear()
    app = FastAPI()
    app.include_router(v1_router)
    app.state.library_scanner = env.scanner
    app.state.task_manager = TaskManager()
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=OWNER, first_name="T"
    )
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield _Api(client, env.scanner, app.state.task_manager)
    await client.aclose()
    await app.state.task_manager.shutdown()
    get_settings.cache_clear()


async def test_scan_endpoints_start_one_scan(api: _Api, env: _Env) -> None:
    _album(env.music / "A" / "B", "A", "B", ["x"])

    started = await api.client.post(
        "/api/v1/library/scan",
        headers={"X-Internal-Token": TOKEN},
        json={"telegram_user_id": OWNER},
    )
    busy = await api.client.post("/api/v1/tma/library/scan")

    assert started.status_code == 202 and started.json() == {"started": True}
    assert busy.status_code == 409
    assert busy.json()["detail"] == "A library scan is already running"
    while api.manager.is_running(SCAN_TASK):
        await asyncio.sleep(0.01)
    again = await api.client.post("/api/v1/tma/library/scan")
    assert again.status_code == 202


async def test_what_a_friends_scan_finds_belongs_to_the_administrator(
    env: _Env,
) -> None:
    _album(env.music / "A" / "B", "A", "B", ["x"])

    report = await env.scanner.scan(FRIEND)

    assert len(report.registered) == 1
    async with env.factory() as session:
        owners = (await session.scalars(select(Request.telegram_user_id))).all()
    assert owners == [OWNER]


async def test_scan_endpoint_needs_the_token(api: _Api) -> None:
    response = await api.client.post(
        "/api/v1/library/scan", json={"telegram_user_id": OWNER}
    )

    assert response.status_code in (401, 403)


async def test_a_mini_app_scan_reports_in_the_mini_app_only(
    api: _Api, env: _Env
) -> None:
    _album(env.music / "A" / "B", "A", "B", ["x"])

    before = await api.client.get("/api/v1/tma/library/scan")
    started = await api.client.post("/api/v1/tma/library/scan")
    while api.manager.is_running(SCAN_TASK):
        await asyncio.sleep(0.01)
    after = await api.client.get("/api/v1/tma/library/scan")

    assert before.json() == {"running": False, "last": None}
    assert started.status_code == 202
    assert env.notifier.sent == []
    last = after.json()["last"]
    assert after.json()["running"] is False
    assert last["registered"] == 1 and last["settling"] == 0
    assert last["albums"] == [{"artist_name": "A", "album_name": "B"}]
    assert last["finished_at"] is not None


async def test_silent_requests_end_with_one_message(
    env: _Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.library.scanner.QUIET_POLL_SECONDS", 0.01)
    for index in range(SUMMARY_THRESHOLD + 1):
        _album(env.music / "A" / f"Album {index}", "A", f"Album {index}", ["x"])
    report = await env.scanner.scan(OWNER)
    parent = report.parent_request_id
    assert parent is not None
    watch = asyncio.create_task(
        env.scanner.watch_quiet(OWNER, parent, len(report.registered))
    )
    await asyncio.sleep(0.05)
    assert [kind for kind, _, _ in env.notifier.sent] == ["library_scan_completed"]

    requests = await _requests(env)
    async with env.factory() as session:
        for index, request in enumerate(requests):
            status = "failed" if index == 0 else "completed"
            await repository.update_request_status(session, request.id, status)
    await asyncio.wait_for(watch, timeout=5)

    kind, request_id, payload = env.notifier.sent[-1]
    assert kind == "library_scan_finished"
    assert request_id == parent
    assert payload == {"registered": SUMMARY_THRESHOLD + 1, "failed": 1}


async def test_an_instrumental_is_no_track(env: _Env) -> None:
    folder = env.music / "Kino" / "Night"
    _album(folder, "Кино", "Ночь", ["One", "Two"])
    song = min(folder.glob("*.flac"))
    copy = song.with_name(f"{song.stem} [Instrumental].flac")
    copy.write_bytes(song.read_bytes())
    os.utime(copy, (0, 0))

    await env.scanner.scan(OWNER)
    [request] = await _requests(env)
    assert len(request.tracks) == 2

    # nor does it make a known folder a new one
    await env.scanner.scan(OWNER)
    assert len(await _requests(env)) == 1


async def test_a_link_to_nowhere_does_not_stop_a_scan(env: _Env) -> None:
    _album(env.music / "A" / "B", "A", "B", ["x"])
    (env.music / "A" / "B" / "gone.flac").symlink_to("/nowhere")
    os.mkfifo(env.music / "A" / "B" / "pipe.flac")
    assert len((await env.scanner.scan(OWNER)).registered) == 1
