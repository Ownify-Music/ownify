"""Trimming in a library with a database."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Mapping
from pathlib import Path
from typing import Any, NamedTuple

import httpx
import pytest
from fastapi import FastAPI
from mutagen.flac import FLAC
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.notification_contract import check_payload
from tests.trim.sounds import make

from app.api.deps import (
    get_session_factory,
    get_track_page_service,
    verify_internal_token,
    verify_tma_user,
)
from app.api.v1.router import router
from app.audio.audio_service import RequestLocks
from app.audio.gapless import GaplessAnalyzer
from app.config import Settings
from app.core.problems import register_problem_handlers
from app.core.task_manager import TaskManager
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.models import Base, Request, Track
from app.lyrics.word_files import read_words, write_lines
from app.lyrics.word_lines import Word, WordLine
from app.pipeline.file_replacer import replace_track_file
from app.trim import service as service_module
from app.trim.service import TrimRefusedError, TrimService
from app.trim.silence import Span

OWNER, OTHER = 7, 8
LRC = "[00:06.00]One\n[00:10.00]Two\n"


class _Audio:
    """Analyses nothing, but holds requests like the real one."""

    def __init__(self) -> None:
        self.locks = RequestLocks()
        self.analyzed: list[str] = []

    def is_working_on(self, request_id: str) -> bool:
        return self.locks.is_held(request_id)

    def paused_for(self, request_ids: list[str]) -> Any:
        return self.locks.hold(request_ids[0])

    async def process_album_audio(self, request_id: str) -> None:
        self.analyzed.append(request_id)


class _Notifier:
    def __init__(self) -> None:
        self.sent: list[tuple[int, dict[str, Any]]] = []

    async def notify(self, *, telegram_user_id: int, notification_type: str,
                     request_id: str, payload: Mapping[str, Any]) -> bool:  # fmt: skip
        check_payload(notification_type, payload)
        self.sent.append((telegram_user_id, dict(payload)))
        return True


class _Rescan:
    asked = 0

    at_once = 0

    async def soon(self) -> None:
        self.asked += 1

    async def now(self) -> bool:
        self.at_once += 1
        return True


class Env(NamedTuple):
    music: Path
    factory: async_sessionmaker[AsyncSession]
    trims: TrimService
    audio: _Audio
    tasks: TaskManager
    notifier: _Notifier
    rescan: _Rescan


@pytest.fixture
async def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Env]:
    monkeypatch.setattr(service_module, "QUIET_SECONDS", 0.05)
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    settings = Settings(MUSIC_DIR=str(tmp_path / "music"))
    audio, tasks, notifier, rescan = _Audio(), TaskManager(), _Notifier(), _Rescan()
    trims = TrimService(
        factory, settings, GaplessAnalyzer(settings), audio, tasks, rescan, notifier,
        is_admin=lambda user: user == OWNER,
    )  # fmt: skip
    yield Env(tmp_path / "music", factory, trims, audio, tasks, notifier, rescan)
    await tasks.shutdown()
    await engine.dispose()


async def _song(env: Env, name: str = "01 - Song.flac", user: int = OWNER,
                request: dict[str, Any] | None = None, **track: Any) -> Track:  # fmt: skip
    """6 s of silence, 6 s of sound, 8 s of silence, measured already."""
    path = env.music / "Band" / "One" / name
    if not path.exists():
        make(path, before=6, sound=6, after=8)
        path.with_suffix(".lrc").write_text(LRC, "utf-8", newline="\n")
    async with env.factory() as session:
        row = Track(**{
            "title": "Song", "file_path": str(path), "duration": 20, "codec": "flac",
            "audio_analyzed_at": "2026-01-01", "leading_silence_ms": 6000,
            "trailing_silence_ms": 8000, "silence_state": "measured", **track,
        })  # fmt: skip
        session.add(
            Request(
                **{
                    "telegram_user_id": user,
                    "source_type": "library",
                    "status": "completed",
                    "artist_name": "Band",
                    "album_name": "One",
                    "audio_quality": "FLAC",
                    "tracks": [row],
                    **(request or {}),
                }
            )  # fmt: skip
        )
        await session.commit()
        return row


async def _rows(env: Env) -> list[Track]:
    async with env.factory() as session:
        return list(await session.scalars(select(Track).order_by(Track.id)))


async def _settled(env: Env) -> None:
    async with asyncio.timeout(5):
        while env.tasks.is_running("trim:analyze"):
            await asyncio.sleep(0.01)
    await asyncio.sleep(0.05)


async def test_long_silence_goes(env: Env) -> None:
    song, same = await _song(env), await _song(env)
    path = Path(str(song.file_path))
    link = env.music.parent / "seeded.flac"
    link.hardlink_to(path)

    done = await env.trims.trim_silence(song.id, OWNER)

    # half a second stays before the sound, one after it
    assert done.duration_ms == pytest.approx(7500, abs=150)
    assert done.removed_ms == pytest.approx(12_500, abs=150)
    assert done.lyrics_moved
    assert path.with_suffix(".lrc").read_text("utf-8").startswith("[00:00.")
    assert FLAC(path).info.length == pytest.approx(7.5, abs=0.15)
    assert FLAC(link).info.length == pytest.approx(20, abs=0.1)
    for row in await _rows(env):
        assert row.trim_start_ms == pytest.approx(5500, abs=100)
        assert row.trimmed_ms == done.removed_ms
        assert (row.audio_analyzed_at, row.trailing_silence_ms) == (None, None)
        assert row.duration in (7, 8)
        assert (row.codec, row.lossy) == ("flac", False)
    await _settled(env)
    assert sorted(env.audio.analyzed) == sorted([song.request_id, same.request_id])
    # once for both requests of the album
    assert (env.rescan.asked, env.rescan.at_once) == (1, 1)
    assert [f.name for f in path.parent.iterdir() if f.name.startswith(".")] == []


async def test_a_part_by_choice_twice(env: Env) -> None:
    song = await _song(env)
    await env.trims.trim(song, Span(1000, 18_000), 20_000, OWNER)
    with pytest.raises(TrimRefusedError, match="changed"):
        await env.trims.trim(song, Span(1000, 18_000), 20_000, OWNER)
    await env.trims.trim(song, Span(2000, 17_000), 17_000, OWNER)
    [row] = await _rows(env)
    assert (row.trim_start_ms, row.trimmed_ms) == (3000, 5000)
    text = Path(str(song.file_path)).with_suffix(".lrc").read_text("utf-8")
    assert text == "[00:03.00]One\n[00:07.00]Two\n"

    # another file takes its place: the whole song again
    whole = make(env.music.parent / "whole.flac", sound=20)
    await replace_track_file(env.factory, Path(str(song.file_path)), whole, env.music)
    [row] = await _rows(env)
    assert (row.trim_start_ms, row.trimmed_ms, row.silence_state) == (0, 0, None)
    text = Path(str(song.file_path)).with_suffix(".lrc").read_text("utf-8")
    assert text == LRC


@pytest.mark.parametrize("span", [Span(0, 4000), Span(0, 20_000), Span(9000, 8000)])
async def test_a_useless_range(env: Env, span: Span) -> None:
    song = await _song(env)
    with pytest.raises(TrimRefusedError, match="invalid_range"):
        await env.trims.trim(song, span, 20_000, OWNER)


async def test_who_may_and_when(env: Env) -> None:
    song = await _song(env, user=OTHER, request={"source_type": "link"})
    assert (await env.trims.offer(song, OTHER))["trailing_ms"] == 8000  # type: ignore[index]
    await _song(env)
    assert await env.trims.offer(song, OTHER) is None
    assert await env.trims.offer(song, OWNER) is not None
    assert await env.trims.offer(None, OWNER) is None
    with pytest.raises(TrimRefusedError, match="not_allowed"):
        await env.trims.trim_silence(song.id, OTHER)
    with pytest.raises(TrimRefusedError, match="not_registered"):
        await env.trims.trim_silence(999, OWNER)

    async with env.audio.locks.hold(song.request_id):
        with pytest.raises(TrimRefusedError, match="busy"):
            await env.trims.trim_silence(song.id, OWNER)
    async with env.factory() as session:
        await repository.update_request_status(
            session, song.request_id, "processing_lyrics", never_from=()
        )
    with pytest.raises(TrimRefusedError, match="busy"):
        await env.trims.trim_silence(song.id, OWNER)


async def test_the_list_and_leaving(env: Env) -> None:
    mine = await _song(
        env, user=OTHER, request={"source_type": "link"}, trailing_silence_ms=30_000
    )
    short = await _song(env, name="02 - B.flac", leading_silence_ms=0,
                        trailing_silence_ms=5000)  # fmt: skip
    await _song(env, name="03 - C.flac")
    assert [t["trailing_ms"] for t in await env.trims.silent_tracks(OWNER)] == [
        30_000,
        8000,
    ]
    assert [t["track_id"] for t in await env.trims.silent_tracks(OTHER)] == [mine.id]
    await env.trims.keep_silence(mine.id, OTHER)
    assert await env.trims.silent_tracks(OTHER) == []
    assert (await env.trims.offer(short, OWNER))["trailing_ms"] is None  # type: ignore[index]


async def test_an_album_is_told_of_once(env: Env) -> None:
    song = await _song(env)
    await env.trims.after_analysis(song.request_id)
    await env.trims.after_analysis(song.request_id)
    [(user, told)] = env.notifier.sent
    assert (user, told["count"]) == (OWNER, 1)
    assert told["tracks"] == [
        {"title": "Song", "leading_ms": 6000, "trailing_ms": 8000}
    ]
    done = await env.trims.trim_request(song.request_id, OWNER)
    assert (done["tracks"], done["failed"]) == (1, [])
    with pytest.raises(TrimRefusedError, match="changed"):
        await env.trims.trim_request(song.request_id, OWNER)


async def test_quiet_requests_do_not_tell(env: Env) -> None:
    song = await _song(env, request={"parent_request_id": "library-scan:1"})
    await env.trims.after_analysis(song.request_id)
    assert env.notifier.sent == []
    assert len(await env.trims.silent_tracks(OWNER)) == 1
    await env.trims.keep_request(song.request_id, OWNER)
    assert await env.trims.silent_tracks(OWNER) == []


async def test_tracks_analyzed_before(env: Env) -> None:
    await _song(env, silence_state=None, trailing_silence_ms=0)
    await env.trims.measure_known()
    [row] = await _rows(env)
    assert row.silence_state == "measured"
    assert row.trailing_silence_ms == pytest.approx(8000, abs=100)


async def test_the_routes(env: Env) -> None:
    song = await _song(env)

    class _Pages:
        async def find(self, _song_id: str) -> Any:
            return type("Found", (), {"row": song})

    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.state.trim_service = env.trims
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=OWNER, first_name="A"
    )
    app.dependency_overrides[verify_internal_token] = lambda: None
    app.dependency_overrides[get_track_page_service] = _Pages
    app.dependency_overrides[get_session_factory] = lambda: env.factory
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1"
    ) as client:
        wave = (await client.get("/tma/tracks/s/waveform")).json()
        assert wave["duration_ms"] == 20_000
        sound = await client.get("/tma/tracks/s/listen")
        assert sound.headers["content-type"] == "audio/mpeg"
        assert len(sound.content) > 100_000

        body = {"start_ms": 0, "end_ms": 1000, "duration_ms": 20_000}
        refused = await client.post("/tma/tracks/s/trim", json=body)
        assert (refused.status_code, refused.json()["code"]) == (422, "invalid_range")
        body["end_ms"] = 19_000
        done = await client.post("/tma/tracks/s/trim", json=body)
        assert done.json() == {
            "duration_ms": 19_000,
            "removed_ms": 1000,
            "lyrics_moved": False,
        }

        listed = (await client.get("/tma/silence")).json()
        assert listed == {"items": []}
        gone = await client.post(f"/tma/silence/{song.id + 5}")
        assert gone.json()["code"] == "not_registered"
        assert (await client.delete(f"/tma/silence/{song.id}")).status_code == 204

        path, user = f"/requests/{song.request_id}/silence", {"telegram_user_id": OWNER}
        assert (await client.post(path, params=user)).json()["code"] == "track_changed"
        assert (await client.delete(path, params=user)).status_code == 204
        user = {"telegram_user_id": OTHER}
        assert (await client.post(path, params=user)).status_code == 403


WORDS = "[00:07.00]<00:07.00>One <00:07.50>more<00:08.00>\n[00:11.00]Two\n"


async def test_what_is_sung_along_is_cut_too(env: Env) -> None:
    song = await _song(env)
    path = Path(str(song.file_path))
    path.with_suffix(".lrc").write_text("[00:07.00]One more\n[00:11.00]Two\n", "utf-8")
    path.with_suffix(".elrc").write_text(WORDS, "utf-8", newline="\n")
    copy = make(path.with_name("01 - Song [Instrumental].flac"), sound=20)

    await env.trims.trim(song, Span(5000, 15_000), 20_000, OWNER)

    assert FLAC(copy).info.length == pytest.approx(10, abs=0.1)
    for beside in (path, copy):
        assert beside.with_suffix(".elrc").read_text("utf-8") == (
            "[00:02.00]<00:02.00>One <00:02.50>more<00:03.00>\n[00:06.00]Two\n"
        )
    target = env.music.parent / "listen.mp3"
    await env.trims.listening_copy(song, target, instrumental=True)
    assert target.exists()

    # one that cannot be cut would no longer go with the track
    copy.write_bytes(b"broken")
    await env.trims.trim(song, Span(0, 8000), 10_000, OWNER)
    assert not copy.exists()
    assert not copy.with_suffix(".elrc").exists()
    with pytest.raises(TrimRefusedError, match="not_registered"):
        await env.trims.listening_copy(song, target, instrumental=True)

    # the whole song again: a copy of the trimmed one is too short for it
    make(copy, sound=8)
    whole = make(env.music.parent / "whole.flac", sound=20)
    await replace_track_file(env.factory, path, whole, env.music)
    assert not copy.exists()
    assert path.with_suffix(".elrc").read_text("utf-8") == WORDS


async def test_ttml_is_cut_too(env: Env) -> None:
    song = await _song(env)
    path = Path(str(song.file_path))
    lines = [
        WordLine(1000, "Gone", translation="Нет"),
        WordLine(7000, "One", (Word(7000, 7500, "One"),), translation="Раз"),
    ]
    write_lines(path, lines)
    await env.trims.trim(song, Span(5000, 15_000), 20_000, OWNER)
    [line] = read_words(path) or []
    assert (line.time_ms, line.text, line.translation) == (2000, "One", "Раз")
    assert line.words == (Word(2000, 2500, "One"),)
    assert "Нет" not in path.with_suffix(".ttml").read_text("utf-8")
