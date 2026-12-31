"""Correcting a line: what changes in the file and what is refused."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.task_manager import TaskManager
from app.db import repository
from app.db.base import Base
from app.db.models import Track
from app.lyrics.lyrics_editor import LyricsEditError, LyricsEditor, replace_line
from app.lyrics.lyrics_reader import read_lyrics

Factory = async_sessionmaker[AsyncSession]

SYNCED = (
    "[ti:Song]\r\n"
    "[00:01.00] AC / DC / Эй\r\n"
    "\r\n"
    "[00:12.00][00:45.1]Hello / Привет \n"
    "[00:20.00]\n"
    "[00:30.00]  Bye / Пока"
)


def test_only_the_text_of_the_line_changes() -> None:
    lines = SYNCED.splitlines(keepends=True)

    def expected(index: int, line: str) -> str:
        return "".join([*lines[:index], line, *lines[index + 1 :]])

    # every time of the line keeps its form, and the end of the line as well
    assert replace_line(SYNCED, 3, " Hi ", "Здравствуй") == expected(
        3, "[00:12.00][00:45.1]Hi / Здравствуй\n"
    )
    assert replace_line(SYNCED, 1, "AC / DC", "Да / нет") == expected(
        1, "[00:01.00] AC / DC / Да/нет\r\n"
    )
    # a gap may get words
    assert replace_line(SYNCED, 4, "Oh", "О") == expected(4, "[00:20.00] Oh / О\n")
    # without a translation the original must stay in one piece
    assert replace_line(SYNCED, 5, "One / two", "") == expected(
        5, "[00:30.00]  One/two"
    )


def test_a_file_in_one_language() -> None:
    plain = "\ufeffone\n\ntwo\n"
    assert replace_line(plain, 2, "three", "ignored") == "\ufeffone\n\nthree\n"
    assert replace_line("a\nb / c\nd", 1, "x / y", None) == "a\nx / y\nd"
    assert replace_line("a\nb", 0, "[Chorus: x2]", None) == "[Chorus: x2]\nb"


@pytest.mark.parametrize(
    ("index", "text", "translation"),
    [
        (99, "x", None),
        (-1, "x", None),
        (0, "x", None),  # a header, no line of the song
        (2, "x", None),  # a blank line without a time
        (1, "  ", "x"),
        (1, "x" * 501, None),
        (1, "x", "x" * 501),
        (1, "x\ny", None),
        (1, "x\u2028y", None),
        (1, "x", "a\rb"),
        (1, "[00:01.00] x", None),
        (1, "[ti:x]", None),
        (1, "x", "[Offset:100]"),
    ],
)
def test_a_text_that_cannot_stand_there(
    index: int, text: str, translation: str | None
) -> None:
    with pytest.raises(LyricsEditError) as refusal:
        replace_line(SYNCED, index, text, translation)
    assert refusal.value.reason == LyricsEditError.INVALID


def test_a_correction_does_not_change_how_the_file_is_read() -> None:
    with pytest.raises(LyricsEditError):
        replace_line("a / b", 0, "a", "")
    with pytest.raises(LyricsEditError):
        replace_line("a", 0, "b / c", None)


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def _track(factory: Factory, path: Path, user: int = 7, **values: str) -> Track:
    async with factory() as session:
        request = await repository.create_request(session, user, "library")
        track = Track(
            request_id=request.id,
            title="Song",
            track_number=1,
            file_path=str(path.with_suffix(".flac")),
            lyrics_file_path=str(path),
            **{"lyrics_status": "translated_low_quality", **values},
        )
        session.add(track)
        await session.commit()
        return track


async def _rows(factory: Factory, path: Path) -> list[Track]:
    async with factory() as session:
        return await repository.list_tracks_with_lyrics_file(session, str(path))


async def test_the_file_and_every_row_of_it(factory: Factory, tmp_path: Path) -> None:
    path = tmp_path / "1.lrc"
    path.write_bytes(SYNCED.encode())
    track = await _track(factory, path)
    await _track(factory, path, user=8, lyrics_status="translated")
    editor = LyricsEditor(factory, tmp_path, TaskManager())
    before = read_lyrics(str(path), tmp_path)
    assert before is not None and before.editable and before.bilingual
    # the line sung twice is one line of the file
    assert [line.index for line in before.lines] == [1, 3, 4, 5, 3]

    await editor.edit_line(track, 3, "Hi", "Привет!", before.version)

    after = read_lyrics(str(path), tmp_path)
    assert after is not None and after.version != before.version
    assert [line.text for line in after.lines if line.index == 3] == ["Hi", "Hi"]
    assert path.read_bytes().startswith(b"[ti:Song]\r\n[00:01.00] AC / DC")
    rows = await _rows(factory, path)
    assert [row.lyrics_status for row in rows] == ["translated", "translated"]
    assert all(row.lyrics_edited_at for row in rows)
    assert sorted(p.name for p in tmp_path.glob("*lyrics*")) == []

    # whoever still has the old text learns about it
    with pytest.raises(LyricsEditError) as refusal:
        await editor.edit_line(track, 3, "Hey", "", before.version)
    assert refusal.value.reason == LyricsEditError.CHANGED


async def test_two_at_once(factory: Factory, tmp_path: Path) -> None:
    path = tmp_path / "1.lrc"
    path.write_text(SYNCED, encoding="utf-8")
    track = await _track(factory, path)
    editor = LyricsEditor(factory, tmp_path, TaskManager())
    version = read_lyrics(str(path), tmp_path).version  # type: ignore[union-attr]
    answers = await asyncio.gather(
        *(editor.edit_line(track, 3, text, "x", version) for text in ("A", "B")),
        return_exceptions=True,
    )
    assert sorted(isinstance(answer, LyricsEditError) for answer in answers) == [
        False,
        True,
    ]


async def test_not_while_a_run_is_on(factory: Factory, tmp_path: Path) -> None:
    path = tmp_path / "1.lrc"
    path.write_text(SYNCED, encoding="utf-8")
    track = await _track(factory, path)
    other = await _track(factory, path, user=8)
    manager = TaskManager()
    editor = LyricsEditor(factory, tmp_path, manager)
    version = read_lyrics(str(path), tmp_path).version  # type: ignore[union-attr]
    stop = asyncio.Event()

    async def run() -> None:
        await stop.wait()

    await manager.spawn(f"lyrics:{other.request_id}", run())
    with pytest.raises(LyricsEditError) as refusal:
        await editor.edit_line(track, 3, "Hi", "", version)
    assert refusal.value.reason == LyricsEditError.BUSY
    await manager.shutdown()


async def test_a_file_that_is_no_utf8_is_only_read(
    factory: Factory, tmp_path: Path
) -> None:
    path = tmp_path / "1.txt"
    path.write_bytes(b"caf\xe9\nbar")
    track = await _track(factory, path)
    found = read_lyrics(str(path), tmp_path)
    assert found is not None and not found.editable
    editor = LyricsEditor(factory, tmp_path, TaskManager())
    with pytest.raises(LyricsEditError):
        await editor.edit_line(track, 1, "x", None, found.version)
    assert path.read_bytes() == b"caf\xe9\nbar"


async def test_the_words_follow_a_correction(factory: Factory, tmp_path: Path) -> None:
    path = tmp_path / "1.lrc"
    path.write_text("[00:01.00] Helo there\n[00:03.00] You\n[00:05.00] Me\n", "utf-8")
    words = path.with_suffix(".elrc")
    others = "[00:03.00]<00:03.00>You<00:04.00>\n[00:05.00]<00:05.00>Me<00:06.00>\n"
    words.write_text(
        "[00:01.00]<00:01.00>Helo <00:01.50>there<00:02.00>\n" + others, "utf-8"
    )
    track = await _track(factory, path)
    before = read_lyrics(str(path), tmp_path)
    assert before is not None
    await LyricsEditor(factory, tmp_path, TaskManager()).edit_line(
        track, 0, "Hello there", None, before.version
    )
    assert words.read_text("utf-8") == (
        "[00:01.00]<00:01.00>Hello <00:01.50>there<00:02.00>\n" + others
    )
