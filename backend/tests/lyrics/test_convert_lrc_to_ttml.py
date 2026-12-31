"""The library's ``.lrc`` files become ``.ttml``."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.trim.sounds import make

from app.db.base import Base
from app.db.models import Track
from app.db.repository import create_request
from app.lyrics import convert_lrc_to_ttml as command
from app.lyrics.convert_lrc_to_ttml import Converter
from app.lyrics.ttml import parse_ttml

Factory = async_sessionmaker[AsyncSession]
LRC = "[00:01.00] All night / Всю ночь\n[00:03.00] Long gone / Давно ушла\n"
WORDS = "[00:01.00]<00:01.00>All <00:01.50>night<00:02.00>\n[00:03.00]Long gone\n"


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def music(tmp_path: Path) -> Path:
    folder = tmp_path / "music" / "Band" / "One"
    folder.mkdir(parents=True)
    return folder


async def _row(factory: Factory, path: Path, **values: object) -> int:
    async with factory() as session:
        request = await create_request(session, 7, "library")
        row = Track(request_id=request.id, lyrics_file_path=str(path), **values)
        row.title = "Song"
        session.add(row)
        await session.commit()
        return int(row.id)


def _names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


async def test_a_library_is_converted(factory: Factory, music: Path) -> None:
    make(music / "1. A.B.flac", sound=8)
    (music / "1. A.B.lrc").write_text(LRC, "utf-8")
    (music / "1. A.B.elrc").write_text(WORDS, "utf-8")
    (music / "2.lrc").write_text("nothing with a time", "utf-8")
    (music / "3.txt").write_text("plain", "utf-8")
    track_id = await _row(
        factory,
        music / "1. A.B.lrc",
        source_language="en",
        translated_as="ru:bilingual",
    )
    before = _names(music)

    counts = await Converter(factory, dry_run=True).run(music.parent)
    assert (counts[command.CONVERTED], counts[command.UNREADABLE]) == (1, 1)
    assert _names(music) == before

    await Converter(factory).run(music.parent)
    assert _names(music) == ["1. A.B.flac", "1. A.B.ttml", "2.lrc", "3.txt"]
    found = parse_ttml((music / "1. A.B.ttml").read_text("utf-8"))
    assert (found.language, found.translation_language) == ("en", "ru")
    assert [line.translation for line in found.lines] == ["Всю ночь", "Давно ушла"]
    assert len(found.lines[0].words) == 2
    # the last line ends with the song
    assert found.lines[1].end_ms == pytest.approx(8000, abs=100)
    async with factory() as session:
        row = await session.get(Track, track_id)
    assert row is not None
    assert row.lyrics_file_path == str(music / "1. A.B.ttml")
    assert row.lyrics_kind == "synced"


async def test_old_files_can_stay(factory: Factory, music: Path) -> None:
    (music / "a.lrc").write_text(LRC, "utf-8")
    await _row(factory, music / "a.lrc", duration=20)
    await Converter(factory, keep=True).run(music)
    assert _names(music) == ["a.lrc", "a.ttml"]
    # no audio file to ask: the database knows how long it is
    found = parse_ttml((music / "a.ttml").read_text("utf-8"))
    assert found.lines[-1].end_ms == 20_000
    # started again: what is there stays, only the old file goes
    written = (music / "a.ttml").read_bytes()
    counts = await Converter(factory).run(music)
    assert counts[command.ALREADY] == 1
    assert _names(music) == ["a.ttml"]
    assert (music / "a.ttml").read_bytes() == written


async def test_languages_nobody_noted_are_recognised(
    factory: Factory, music: Path
) -> None:
    lines = [
        ("In the middle of the night I am walking home", "Среди ночи я иду домой"),
        ("And nobody is waiting there for me", "И никто меня там не ждёт"),
        ("The rain has washed away my name", "Дождь смыл моё имя с мокрых стен"),
    ]
    text = "".join(
        f"[00:0{at}.00] {one} / {other}\n" for at, (one, other) in enumerate(lines)
    )
    (music / "a.lrc").write_text(text, "utf-8")
    await Converter(factory).run(music)
    found = parse_ttml((music / "a.ttml").read_text("utf-8"))
    assert (found.language, found.translation_language) == ("en", "ru")


async def test_plain_lyrics_with_times_for_their_words(
    factory: Factory, music: Path
) -> None:
    (music / "a.txt").write_text("All night\nLong gone\n", "utf-8")
    (music / "a.elrc").write_text(WORDS, "utf-8")
    track_id = await _row(factory, music / "a.txt", lyrics_kind="plain")
    await Converter(factory).run(music)
    assert _names(music) == ["a.ttml"]
    async with factory() as session:
        row = await session.get(Track, track_id)
    assert row is not None and row.lyrics_kind == "synced"


async def test_a_link_is_not_followed(
    factory: Factory, music: Path, tmp_path: Path
) -> None:
    (tmp_path / "secret").write_text(LRC, "utf-8")
    (music / "a.lrc").symlink_to(tmp_path / "secret")
    assert not await Converter(factory).run(music)
    assert _names(music) == ["a.lrc"]
