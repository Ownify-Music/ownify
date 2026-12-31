"""Unit tests for per-track lyrics processing (failure isolation, LLM budget)."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.lyrics.runs import read

import app.db.models  # noqa: F401
from app.db.base import Base
from app.db.lyrics_statuses import LYRICS_FAILED
from app.db.models import Track
from app.db.repository import create_request
from app.lyrics import track_files, translation_step
from app.lyrics.llm_client import LlmBudget
from app.lyrics.prompts import PromptTerm
from app.lyrics.track_lyrics import TrackLyricsProcessor


@pytest.fixture
async def session_factory() -> async_sessionmaker[AsyncSession]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def _seed_track(session_factory: async_sessionmaker[AsyncSession]) -> int:
    async with session_factory() as session:
        request = await create_request(session, 42, "text")
        track = Track(
            request_id=request.id,
            title="Airbag",
            track_number=1,
            file_path="/data/music/A/B/01 - Airbag.flac",
            lyrics_status="pending",
        )
        session.add(track)
        await session.commit()
        return int(track.id)


def _processor(
    session_factory: async_sessionmaker[AsyncSession],
) -> TrackLyricsProcessor:
    return TrackLyricsProcessor(
        session_factory,
        lyrics_provider=None,  # type: ignore[arg-type]
        translator=None,  # type: ignore[arg-type]
        translation_enabled=True,
        detect_language_enabled=False,
        low_quality_ratio=0.3,
        cjk_romanize=False,
    )


async def _track_status(
    session_factory: async_sessionmaker[AsyncSession], track_id: int
) -> str | None:
    async with session_factory() as session:
        track = await session.get(Track, track_id)
        return track.lyrics_status if track else None


@pytest.mark.asyncio
async def test_track_exception_marks_track_failed_and_does_not_raise(
    session_factory: async_sessionmaker[AsyncSession],
    caplog: pytest.LogCaptureFixture,
) -> None:
    track_id = await _seed_track(session_factory)
    processor = _processor(session_factory)

    async def _boom(*_args: Any) -> str:
        raise OSError("read-only file system")

    processor._process = _boom  # type: ignore[method-assign]

    with caplog.at_level(logging.ERROR):
        status = await processor.process(
            {"id": track_id}, "ru", "translated", LlmBudget(5)
        )

    assert status == LYRICS_FAILED
    assert await _track_status(session_factory, track_id) == LYRICS_FAILED
    assert f"track={track_id} failed unexpectedly" in caplog.text


@pytest.mark.asyncio
async def test_unreachable_track_row_is_only_logged(
    session_factory: async_sessionmaker[AsyncSession],
    caplog: pytest.LogCaptureFixture,
) -> None:
    processor = _processor(session_factory)

    async def _boom(*_args: Any) -> str:
        raise RuntimeError("database is locked")

    async def _update_fails(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("database is locked")

    processor._process = _boom  # type: ignore[method-assign]
    processor._update_track = _update_fails  # type: ignore[method-assign]

    with caplog.at_level(logging.ERROR):
        status = await processor.process({"id": 7}, "ru", "translated", LlmBudget(5))

    assert status == LYRICS_FAILED
    assert "could not mark track=7 failed" in caplog.text


@pytest.mark.asyncio
async def test_cancellation_is_not_swallowed(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    processor = _processor(session_factory)

    async def _cancelled(*_args: Any) -> str:
        raise asyncio.CancelledError

    processor._process = _cancelled  # type: ignore[method-assign]

    with pytest.raises(asyncio.CancelledError):
        await processor.process({"id": 1}, "ru", "translated", LlmBudget(5))


def test_llm_budget_limits_calls_and_non_positive_is_unlimited() -> None:
    limited = LlmBudget(2)
    assert [limited.try_take() for _ in range(3)] == [True, True, False]
    assert limited.exhausted is True

    unlimited = LlmBudget(0)
    assert all(unlimited.try_take() for _ in range(100))
    assert unlimited.exhausted is False


# ─── Blocking work off the event loop ────────────────────────────────────────


@pytest.mark.asyncio
async def test_detection_romanization_and_writes_run_off_the_loop(
    session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Any,
) -> None:
    import threading

    from app.lyrics import track_lyrics as module
    from app.lyrics.lyrics_provider import LyricsResult

    loop_thread = threading.get_ident()
    threads: dict[str, int] = {}

    def _detect(text: str) -> str:
        threads["detect"] = threading.get_ident()
        return "ja"

    def _romanize(text: str) -> str:
        threads["romanize"] = threading.get_ident()
        return text

    original_write = track_files.write_lyrics

    def _write(path: str, content: str) -> None:
        threads["write"] = threading.get_ident()
        original_write(path, content)

    monkeypatch.setattr(module, "detect_language", _detect)
    monkeypatch.setattr(translation_step, "romanize_document", _romanize)
    monkeypatch.setattr(track_files, "write_lyrics", _write)

    async with session_factory() as session:
        request = await create_request(session, 42, "text")
        track = Track(
            request_id=request.id,
            title="Song",
            track_number=1,
            file_path=str(tmp_path / "01 - Song.flac"),
            lyrics_status="pending",
        )
        session.add(track)
        await session.commit()
        track_id = int(track.id)

    processor = TrackLyricsProcessor(
        session_factory,
        lyrics_provider=None,  # type: ignore[arg-type]
        translator=None,  # type: ignore[arg-type]
        translation_enabled=False,
        detect_language_enabled=True,
        low_quality_ratio=0.3,
        cjk_romanize=True,
    )

    async def _fetch(*_args: Any) -> LyricsResult:
        return LyricsResult(kind="plain", text="歌詞", provider="test")

    processor.fetch_lyrics = _fetch  # type: ignore[method-assign]

    status = await processor.process({"id": track_id}, "ru", "translated", LlmBudget(5))

    assert status == "untranslated"
    assert (tmp_path / "01 - Song.txt").read_text(encoding="utf-8") == "歌詞"
    assert set(threads) == {"detect", "romanize", "write"}
    assert loop_thread not in threads.values()


@pytest.mark.asyncio
async def test_lyrics_of_a_trimmed_track_move_with_the_cut(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Any
) -> None:
    from app.lyrics.lyrics_provider import LyricsResult

    song = {"title": "Song", "file_path": str(tmp_path / "1.flac"), "duration": 100}
    async with session_factory() as session:
        request = await create_request(session, 42, "text")
        # another row of the file knows of the cut
        old = tmp_path / "1.lrc"
        song["lyrics_file_path"] = str(old)
        cut = Track(
            request_id=request.id, trim_start_ms=10_000, trimmed_ms=20_400, **song
        )
        track = Track(request_id=request.id, lyrics_status="pending", **song)
        session.add_all([cut, track])
        await session.commit()
        track_id, other_id = int(track.id), int(cut.id)
    asked: list[Any] = []

    class _Provider:
        async def get_best(self, *names: Any, **_: Any) -> LyricsResult:
            asked.append(names[3])
            text = "[00:01.00]Gone\n[00:12.00]Kept\n[01:55.00]Late\n"
            return LyricsResult(kind="synced", text=text, provider="test")

    processor = TrackLyricsProcessor(
        session_factory,
        lyrics_provider=_Provider(),  # type: ignore[arg-type]
        translator=None,  # type: ignore[arg-type]
        translation_enabled=False,
        detect_language_enabled=False,
        low_quality_ratio=0.3,
        cjk_romanize=False,
    )
    await processor.process({"id": track_id, **song}, "ru", "translated", LlmBudget(5))
    # looked for by the length of the whole song
    assert asked == [120]
    assert read(str(tmp_path / "1.ttml")) == "[00:02.00] Kept"
    # the file has another name now, and the other row knows it
    async with session_factory() as session:
        other = await session.get(Track, other_id)
    assert other is not None
    assert other.lyrics_file_path == str(tmp_path / "1.ttml")


# ─── Lyrics files already on disk ─────────────────────────────────────────────

_ENGLISH_LRC = (
    "[00:01.00]In the next world war in a jackknifed juggernaut\n"
    "[00:05.00]I am born again in the neon sign\n"
    "[00:09.00]Scrolling up and down I am born again\n"
    "[00:13.00]In an interstellar burst I am back to save the universe\n"
)


async def _adopt_file(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Any, content: str
) -> tuple[str, Track]:
    track_id = await _seed_track(session_factory)
    audio = tmp_path / "01 - Airbag.flac"
    audio.write_bytes(b"audio")
    (tmp_path / "01 - Airbag.lrc").write_text(content, encoding="utf-8")
    async with session_factory() as session:
        row = await session.get(Track, track_id)
        assert row is not None
        row.file_path = str(audio)
        await session.commit()
    processor = TrackLyricsProcessor(
        session_factory,
        lyrics_provider=None,  # type: ignore[arg-type]
        translator=None,  # type: ignore[arg-type]
        translation_enabled=True,
        detect_language_enabled=True,
        low_quality_ratio=0.3,
        cjk_romanize=False,
    )
    status = await processor._process(
        {"id": track_id, "file_path": str(audio)}, "ru", "translated", LlmBudget(5)
    )
    async with session_factory() as session:
        track = await session.get(Track, track_id)
    assert track is not None
    return status, track


@pytest.mark.asyncio
async def test_an_original_left_by_an_earlier_run_stays_untranslated(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Any
) -> None:
    status, track = await _adopt_file(session_factory, tmp_path, _ENGLISH_LRC)

    assert status == "untranslated"
    assert (track.lyrics_status, track.lyrics_kind) == ("untranslated", "synced")
    assert track.source_language == "en"


@pytest.mark.asyncio
async def test_a_bilingual_file_on_disk_counts_as_translated(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Any
) -> None:
    bilingual = "".join(
        f"{line} / Перевод строки\n" for line in _ENGLISH_LRC.splitlines()
    )

    status, track = await _adopt_file(session_factory, tmp_path, bilingual)

    assert status == "translated"
    assert track.lyrics_status == "translated"


@pytest.mark.asyncio
async def test_the_model_is_told_the_names_and_the_terms(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    asked: list[tuple[str, str, str]] = []

    class _Glossary:
        async def terms_in(self, *song: str) -> tuple[PromptTerm, ...]:
            asked.append(song)
            return (PromptTerm("a", "b"),)

    processor = _processor(session_factory)
    record = {"title": "Airbag", "album_name": "OK", "album_artist": "Radiohead"}
    assert await processor._song(record, "ru", "text") == (
        "Radiohead",
        "OK",
        "Airbag",
        (),
    )
    processor._glossary = _Glossary()  # type: ignore[assignment]
    record["artist_name"] = "Thom"
    song = await processor._song(record, "ru", "text")
    assert song == ("Thom", "OK", "Airbag", (("a", "b", ""),))
    assert asked == [("Thom", "ru", "text")]


def test_lyrics_files_are_readable_like_the_audio_files(tmp_path: Any) -> None:
    target = tmp_path / "song.lrc"

    track_files.write_lyrics(str(target), "[00:01.00]la\n")

    assert target.read_text(encoding="utf-8") == "[00:01.00]la\n"
    assert target.stat().st_mode & 0o777 == 0o666 & ~_umask()


def _umask() -> int:
    import os

    mask = os.umask(0)
    os.umask(mask)
    return mask
