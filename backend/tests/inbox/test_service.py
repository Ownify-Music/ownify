"""Imports from the inbox into a library with a database."""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any, NamedTuple

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.inbox.audio import make
from tests.notification_contract import check_payload
from tests.request_rows import requests_of

import app.db.models  # noqa: F401
from app.api.deps import verify_tma_user
from app.api.v1.router import router as v1_router
from app.config import Settings, get_settings
from app.core.problems import register_problem_handlers
from app.core.task_manager import TaskManager
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.base import Base
from app.inbox import service
from app.inbox.albums import IncomingTrack
from app.inbox.filing import Filer
from app.inbox.polishing import Polisher
from app.inbox.report import ImportReport, State
from app.inbox.service import BadFolderError, ImportOptions, Inbox
from app.library.file_tags import read_file_tags
from app.library.scanner import LibraryScanner
from app.pipeline.request_pipeline import RequestPipeline

OWNER = 7


class _Notifier:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def notify(self, *, notification_type: str, payload: Mapping[str, Any],
                     **_: Any) -> None:  # fmt: skip
        check_payload(notification_type, payload)
        self.sent.append(dict(payload))


class _Rescan:
    def __init__(self) -> None:
        self.asked = 0

    async def soon(self) -> None:
        self.asked += 1


class _Audio:
    def __init__(self) -> None:
        self.runs: list[str] = []

    async def process_album_audio(self, request_id: str) -> None:
        self.runs.append(request_id)


class _Lyrics:
    """Finishes the request like a lyrics run does."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = factory
        self.runs: list[str] = []
        self.at_once = self.most_at_once = 0

    async def process_album_lyrics(self, request_id: str) -> None:
        self.at_once += 1
        self.most_at_once = max(self.most_at_once, self.at_once)
        await asyncio.sleep(0.01)
        self.at_once -= 1
        self.runs.append(request_id)
        async with self._factory() as session:
            await repository.update_request_status(session, request_id, "completed")


class _Env(NamedTuple):
    folder: Path
    music: Path
    inbox: Inbox
    tasks: TaskManager
    notifier: _Notifier
    lyrics: _Lyrics
    factory: async_sessionmaker[AsyncSession]
    scanner: LibraryScanner
    audio: _Audio
    rescan: _Rescan

    async def run(self, **options: Any) -> ImportReport:
        report = await self.inbox.start(
            OWNER, self.tasks, replace(self.inbox.defaults(), **options)
        )
        assert report is not None
        await self.wait()
        return report

    async def wait(self) -> None:
        while any(self.tasks.is_running(f"inbox:{n}") for n in ("import", "polish")):
            await asyncio.sleep(0.01)

    async def requests(self) -> list[Any]:
        async with self.factory() as session:
            rows = await requests_of(session, OWNER)
            return [
                await repository.get_request_with_tracks(session, row.id)
                for row in rows
            ]

    def library(self) -> list[str]:
        return sorted(
            path.relative_to(self.music).as_posix()
            for path in self.music.rglob("*")
            if path.is_file()
        )


@pytest.fixture
async def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[_Env]:
    monkeypatch.setattr(service, "ASKED_SETTLE_SECONDS", -1.0)
    monkeypatch.setattr(service, "SPARE_BYTES", 0)
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'inbox.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    folder, music = tmp_path / "import", tmp_path / "music"
    folder.mkdir()
    music.mkdir()
    settings = Settings(
        music_dir=str(music),
        import_dir=str(folder),
        library_scan_settle_seconds=0,
        telegram_allowed_user_ids=str(OWNER),
    )
    tasks, notifier, lyrics = TaskManager(), _Notifier(), _Lyrics(factory)
    audio, rescan = _Audio(), _Rescan()
    pipeline = RequestPipeline(factory, task_manager=tasks,
                               lyrics_service=lyrics, audio_service=audio)  # fmt: skip
    scanner = LibraryScanner(factory, settings, pipeline)
    inbox = Inbox(
        factory,
        settings,
        scanner,
        Filer(factory, pipeline, music),
        Polisher(factory, pipeline, tasks, poll_seconds=0.01),
        rescan,  # type: ignore[arg-type]
        notifier,  # type: ignore[arg-type]
    )
    yield _Env(folder, music, inbox, tasks, notifier, lyrics, factory, scanner,
               audio, rescan)  # fmt: skip
    await tasks.shutdown()
    await engine.dispose()


def _album(folder: Path, count: int = 2, **tags: str) -> list[Path]:
    return [
        make(folder / f"{n:02d} - Song {n}.flac", tone=200 * n, **tags)
        for n in range(1, count + 1)
    ]


async def test_an_untagged_album_becomes_a_request(env: _Env) -> None:
    originals = _album(env.folder / "Artist - Album (1999)")
    before = [path.read_bytes() for path in originals]
    (env.folder / "Artist - Album (1999)" / "cover.jpg").write_bytes(b"\xff\xd8\xff x")
    originals[0].with_suffix(".lrc").write_text("[00:01.00] a\n[00:02.00] b", "utf-8")

    report = await env.run()

    assert env.library() == [
        "Artist/Album/01 - Song 1.flac", "Artist/Album/01 - Song 1.ttml",
        "Artist/Album/02 - Song 2.flac", "Artist/Album/cover.jpg",
    ]  # fmt: skip
    [request] = await env.requests()
    assert request.source_type == "library"
    assert (request.artist_name, request.album_name) == ("Artist", "Album")
    assert request.status == "completed"
    assert request.parent_request_id == f"inbox:{report.id}"
    assert [track.wanted for track in request.tracks] == [False, False]
    tags = read_file_tags(str(env.music / "Artist/Album/02 - Song 2.flac"))
    assert tags is not None
    assert (tags.title, tags.artist, tags.album, tags.track_number) == (
        "Song 2", "Artist", "Album", 2,
    )  # fmt: skip
    assert [path.read_bytes() for path in originals] == before
    assert env.notifier.sent == [
        {
            "stopped": None, "albums": 1, "singles": 0, "tracks": 2, "present": 0,
            "left": 0, "names": [{"artist_name": "Artist", "album_name": "Album"}],
        }
    ]  # fmt: skip


async def test_a_dry_run_changes_nothing(env: _Env) -> None:
    _album(env.folder / "Artist - Album")
    report = await env.run(dry_run=True)
    assert (report.state, report.counts, report.albums_total) == (
        State.FINISHED, {"imported": 2}, 1,
    )  # fmt: skip
    assert env.library() == []
    assert await env.requests() == []
    assert env.notifier.sent == []
    assert (await env.run()).counts == {"imported": 2}


async def test_a_move_empties_the_folder(env: _Env) -> None:
    [first, _] = _album(env.folder / "x" / "Artist - Album" / "CD1")
    first.with_suffix(".txt").write_text("words", "utf-8")
    (env.folder / "x/Artist - Album/folder.jpg").write_bytes(b"\xff\xd8\xff x")
    await env.run(strategy="move")
    assert list(env.folder.iterdir()) == []
    assert "Artist/Album/cover.jpg" in env.library()


async def test_what_was_met_is_not_taken_twice(env: _Env) -> None:
    [first, _] = _album(env.folder / "Artist - Album")
    await env.run()
    assert (await env.run()).files_total == 0
    (env.music / "Artist/Album/01 - Song 1.flac").unlink()
    assert (await env.run()).files_total == 0
    again = await env.run(again=True)
    assert again.counts == {"imported": 1, "present": 1}
    # the library's file got tags, its audio is the same
    os.utime(first, (1, 1))
    assert (await env.run()).counts == {"present": 1}


async def test_conflicts(env: _Env) -> None:
    _album(env.folder / "Artist - Album", 1)
    await env.run()
    better = make(env.folder / "new" / "Artist - Album" / "01 - Song 1.flac", tone=900)

    left = await env.run()
    assert left.counts == {"conflict": 1}
    assert [(f.path, f.outcome, f.existing) for f in left.left] == [
        ("new/Artist - Album/01 - Song 1.flac", "conflict",
         "Artist/Album/01 - Song 1.flac")
    ]  # fmt: skip

    both = await env.run(choices={"new/Artist - Album/01 - Song 1.flac": "keep_both"})
    assert both.counts == {"imported": 1}
    assert env.library() == [
        "Artist/Album/01 - Song 1 (2).flac", "Artist/Album/01 - Song 1.flac",
    ]  # fmt: skip

    make(better, tone=1000)
    old = await env.requests()
    env.audio.runs.clear()
    env.rescan.asked = 0
    assert (await env.run(on_conflict="replace")).counts == {"replaced": 1}
    assert len(await env.requests()) == len(old)
    # the player reads the new file, and its loudness is measured
    [first] = [r for r in old if r.tracks[0].file_path.endswith("01 - Song 1.flac")]
    assert env.audio.runs == [first.id]
    assert env.rescan.asked == 1
    assert better.exists()
    mp3 = make(env.folder / "Artist - Album" / "01 - Song 1.mp3", tone=300)
    assert (await env.run(on_conflict="replace")).counts == {"not_replaced": 1}
    assert mp3.exists()


async def test_two_files_of_one_song_in_the_same_folder(env: _Env) -> None:
    _album(env.folder / "Artist - Album", 1)
    make(env.folder / "Artist - Album" / "01 - Song 1.mp3")
    assert (await env.run()).counts == {"imported": 1, "conflict": 1}


async def test_the_watch_takes_only_what_is_new_and_quiet(env: _Env) -> None:
    _album(env.folder / "Artist - Album")
    (env.folder / "junk.mp3").write_bytes(b"junk")
    await env.inbox._look(env.tasks)
    await env.wait()
    [summary] = env.notifier.sent
    assert (summary["tracks"], summary["left"]) == (2, 1)
    report = env.inbox.report
    await env.inbox._look(env.tasks)
    assert env.inbox.report is report
    assert (await env.run()).counts == {"unreadable": 1}

    env.inbox._settings.library_scan_settle_seconds = 3600
    make(env.folder / "Other - Song.mp3")
    await env.inbox._look(env.tasks)
    assert not env.inbox.running


async def test_files_met_before_do_not_unsettle_a_folder(
    env: _Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    [song] = _album(env.folder / "heap", 1, artist="Artist", album="Album")
    (env.folder / "heap" / "junk.mp3").write_bytes(b"junk")
    await env.run()
    await asyncio.sleep(0.6)
    monkeypatch.setattr(service, "ASKED_SETTLE_SECONDS", 0.5)
    # as a link into the library does: neither size nor modification time change
    song.chmod(0o600)
    report = await env.run()
    assert (report.counts, report.settling) == ({"unreadable": 1}, 0)


async def test_a_few_albums_at_a_time_and_after_a_restart(env: _Env) -> None:
    for number in range(8):
        _album(env.folder / f"Artist - Album {number}", 1)
    await env.run()
    assert len(env.lyrics.runs) == 8
    assert env.lyrics.most_at_once <= 3
    async with env.factory() as session:
        await repository.create_request(
            session, OWNER, "library", parent_request_id="inbox:old",
            status="processing_lyrics",
        )  # fmt: skip
    env.inbox._settings.import_watch_minutes = 0
    await env.inbox.run_watch(env.tasks)
    await env.wait()
    assert len(env.lyrics.runs) == 9


async def test_a_scan_does_not_register_the_import_again(env: _Env) -> None:
    _album(env.folder / "Artist - Album")
    await env.run()
    assert (await env.scanner.scan(OWNER)).registered == []


async def test_stopping_ends_after_the_album(env: _Env) -> None:
    for number in range(3):
        _album(env.folder / f"Artist - Album {number}", 1)
    report = await env.inbox.start(OWNER, env.tasks, env.inbox.defaults())
    assert report is not None
    assert await env.inbox.start(OWNER, env.tasks, env.inbox.defaults()) is None
    assert env.inbox.stop()
    await env.wait()
    assert report.state == State.CANCELLED
    assert report.files_done < 3
    assert not env.inbox.stop()


async def test_a_disk_without_space(env: _Env, monkeypatch: pytest.MonkeyPatch) -> None:
    _album(env.folder / "Artist - Album")
    monkeypatch.setattr(service, "SPARE_BYTES", 10**18)
    report = await env.run()
    assert (report.state, env.library()) == (State.DISK_FULL, [])
    assert env.notifier.sent[0]["stopped"] == "disk_full"


async def test_a_sound_that_is_recognised(env: _Env) -> None:
    class Ears:
        enabled = True
        problem = None

        async def identify(self, tracks: list[IncomingTrack]) -> list[IncomingTrack]:
            return [
                replace(
                    t, title="Heard", artist="Artist", album="Album", track_number=3
                )
                if t.path.stem == "03"
                else t
                for t in tracks
            ]

    _album(env.folder / "Artist - Album", 1)
    make(env.folder / "Artist - Album" / "03.flac", title="Track 3")
    make(env.folder / "?" / "x.flac")
    env.inbox._recognizer = Ears()
    report = await env.run()
    assert "Artist/Album/03 - Heard.flac" in env.library()
    tags = read_file_tags(str(env.music / "Artist/Album/03 - Heard.flac"))
    assert tags is not None and tags.title == "Heard"
    assert report.counts == {"imported": 2, "unknown": 1}


async def test_folders_nothing_is_imported_from(env: _Env) -> None:
    for folder in (env.music, env.music / "x", env.music.parent, Path("relative")):
        with pytest.raises(BadFolderError):
            env.inbox.check_folder(folder)
    (env.folder / "sub").mkdir()
    assert env.inbox.check_folder(env.folder / "sub")


async def test_a_compilation_keeps_its_artists(env: _Env) -> None:
    for number, artist in enumerate(("One", "Two"), start=1):
        make(env.folder / "h" / f"{number}.flac", tone=200 * number,
             title=f"S{number}", artist=artist, album="Hits")  # fmt: skip
    await env.run()
    [request] = await env.requests()
    assert request.artist_name == "Various Artists"
    assert sorted(track.artist_name for track in request.tracks) == ["One", "Two"]


def test_options_are_those_of_the_settings(env: _Env) -> None:
    assert env.inbox.defaults() == ImportOptions(folder=env.folder)


# ─── API ──────────────────────────────────────────────────────────────────────


@pytest.fixture
async def api(env: _Env, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Any]:
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", "token")
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", f"{OWNER},8")
    monkeypatch.setenv("TELEGRAM_ADMIN_USER_IDS", str(OWNER))
    get_settings.cache_clear()
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(v1_router)
    app.state.inbox, app.state.task_manager = env.inbox, env.tasks
    user = {"id": OWNER}
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=user["id"], first_name="T"
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        client.user = user  # type: ignore[attr-defined]
        yield client
    get_settings.cache_clear()


async def test_an_import_from_the_mini_app(api: Any, env: _Env) -> None:
    _album(env.folder / "Artist - Album")
    path = "/api/v1/tma/library/import"
    assert (await api.get(path)).json()["report"] is None

    started = await api.post(path, json={"dry_run": True})
    busy = await api.post(path, json={})
    assert (started.status_code, started.json()["running"]) == (202, True)
    assert (busy.status_code, busy.json()["params"]) == (409, {"what": "import"})
    await env.wait()
    status = (await api.get(path)).json()
    assert status["running"] is False
    assert status["report"]["counts"] == {"imported": 2}
    assert status["report"]["albums"][0]["target"] == "Artist/Album"
    assert (await api.delete(path)).status_code == 200
    assert (await api.post(path, json={"on_conflict": "x"})).status_code == 422

    api.user["id"] = 8
    for call in (api.get(path), api.post(path, json={}), api.delete(path)):
        assert (await call).json()["code"] == "admin_only"


async def test_an_import_from_the_command_line(api: Any, env: _Env) -> None:
    path, headers = "/api/v1/library/import", {"X-Internal-Token": "token"}
    assert (await api.post(path, json={})).status_code == 401
    refused = await api.post(path, json={"folder": str(env.music)}, headers=headers)
    assert (refused.status_code, refused.json()["code"]) == (422, "invalid_request")
    other = env.folder.parent / "elsewhere"
    _album(other / "Artist - Album")
    assert (
        await api.post(path, json={"folder": str(other)}, headers=headers)
    ).status_code == 202
    await env.wait()
    assert len(await env.requests()) == 1
    assert env.notifier.sent == []
    assert (await api.get(path, headers=headers)).json()["report"][
        "state"
    ] == "finished"
    assert (await api.delete(path, headers=headers)).status_code == 200
