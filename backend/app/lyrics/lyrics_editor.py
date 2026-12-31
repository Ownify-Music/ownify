"""Correcting one line of a lyrics file.

Only the text of that line changes: its times, and those of its words, the
headers and every other line stay. The correction names the version of the file it was
made from, so nobody overwrites what somebody else, or a lyrics run, wrote
meanwhile. The file is all there is: a player reads it as it is now.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.task_manager import TaskManager, lyrics_task
from app.db import repository
from app.db.lyrics_statuses import LYRICS_PENDING
from app.db.models import Track
from app.lyrics.lrc import TIMESTAMP_RE, parse_lrc
from app.lyrics.lyrics_files import is_bilingual, write_atomic
from app.lyrics.lyrics_reader import BOM, read_file, version_of
from app.lyrics.romanizer import BILINGUAL_SEPARATOR
from app.lyrics.ttml import is_ttml, replace_ttml_line
from app.lyrics.word_files import CHANGING, follow_lyrics

MAX_TEXT = 500

_TIMES_RE = re.compile(rf"\s*(?:{TIMESTAMP_RE.pattern})+")
# headers a player would take for facts about the song
_HEADER_RE = re.compile(r"\[(?:ti|ar|al|au|by|re|ve|la|id|length|offset|tool):", re.I)


class LyricsEditError(Exception):
    """The line cannot be corrected; ``reason`` names why."""

    CHANGED = "changed"
    BUSY = "busy"
    INVALID = "invalid"

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


class LyricsEditor:
    """Writes corrections into the lyrics files and marks their tracks."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        music_dir: Path,
        task_manager: TaskManager,
    ) -> None:
        self._session_factory = session_factory
        self._music_dir = music_dir
        self._task_manager = task_manager
        self._lock = asyncio.Lock()

    async def edit_line(
        self,
        track: Track,
        index: int,
        text: str,
        translation: str | None,
        version: str,
    ) -> None:
        """Replace the text of line ``index`` of the track's lyrics file.

        Raises:
            LyricsEditError: the file is another one by now, a lyrics run is
                about to replace it, or the text cannot stand on a line.
            OSError: the file cannot be written.
        """
        path = track.lyrics_file_path
        if path is None:
            raise LyricsEditError(LyricsEditError.CHANGED, "The lyrics are gone")
        async with self._lock:
            await self._check_no_run(path)
            await asyncio.to_thread(
                self._rewrite, path, index, text, translation, version
            )
            async with self._session_factory() as session:
                await repository.mark_lyrics_edited(session, path)

    async def _check_no_run(self, path: str) -> None:
        async with self._session_factory() as session:
            rows = await repository.list_tracks_with_lyrics_file(session, path)
        if not rows or any(
            row.lyrics_status == LYRICS_PENDING
            or self._task_manager.is_running(lyrics_task(row.request_id))
            for row in rows
        ):
            raise LyricsEditError(
                LyricsEditError.BUSY, "A lyrics run is working on this track"
            )

    def _rewrite(
        self, path: str, index: int, text: str, translation: str | None, version: str
    ) -> None:
        with CHANGING:
            data = read_file(path, self._music_dir)
            if data is None or version_of(data) != version:
                raise LyricsEditError(
                    LyricsEditError.CHANGED, "The lyrics were changed meanwhile"
                )
            try:
                content = data.decode("utf-8")
            except UnicodeDecodeError:
                raise _invalid("The lyrics file is not UTF-8") from None
            changed = replace_line(content, index, text, translation)
            if changed != content:
                write_atomic(path, changed.encode("utf-8"))
                follow_lyrics(Path(path))


def replace_line(content: str, index: int, text: str, translation: str | None) -> str:
    """``content`` with another text on line ``index``.

    Raises:
        LyricsEditError: ``invalid``.
    """
    if is_ttml(content):
        return _replace_in_ttml(content, index, text, translation)
    bom, content = (BOM, content[1:]) if content.startswith(BOM) else ("", content)
    lines = content.splitlines(keepends=True)
    if not 0 <= index < len(lines):
        raise _invalid("There is no such line")
    bilingual = is_bilingual(content)
    body = lines[index].splitlines()[0]
    ending = lines[index][len(body) :]
    times = _TIMES_RE.match(body)
    if parse_lrc(content) and times is None:
        raise _invalid("The line has no time")
    prefix = times.group(0) if times else ""
    old = body[len(prefix) :]
    space = old[: len(old) - len(old.lstrip())]
    if prefix and not old.strip():
        space = " "
    lines[index] = prefix + space + _joined(text, translation, bilingual) + ending
    result = "".join(lines)
    if is_bilingual(result) != bilingual:
        # the whole file would be read in another way
        raise _invalid("The line would change how the file is read")
    return bom + result


def _replace_in_ttml(
    content: str, index: int, text: str, translation: str | None
) -> str:
    original, translated = _checked(text), _checked(translation or "")
    if not original:
        raise _invalid("The original is empty")
    try:
        result = replace_ttml_line(content, index, original, translated)
    except ValueError as error:
        raise _invalid(str(error)) from None
    if is_bilingual(result) != is_bilingual(content):
        # nobody could put the translations back
        raise _invalid("The line would change how the file is read")
    return result


def _joined(text: str, translation: str | None, bilingual: bool) -> str:
    original = _checked(text)
    if not original:
        raise _invalid("The original is empty")
    if not bilingual:
        return original
    translated = _checked(translation or "").replace(BILINGUAL_SEPARATOR, "/")
    if translated:
        return f"{original}{BILINGUAL_SEPARATOR}{translated}"
    # alone, its own separator would cut it in two
    return original.replace(BILINGUAL_SEPARATOR, "/")


def _checked(text: str) -> str:
    text = text.strip()
    if len(text) > MAX_TEXT:
        raise _invalid("The text is too long")
    if len(text.splitlines()) > 1 or "\0" in text:
        raise _invalid("The text is more than one line")
    if TIMESTAMP_RE.match(text) or _HEADER_RE.match(text):
        raise _invalid("The text begins with a time or a header")
    return text


def _invalid(message: str) -> LyricsEditError:
    return LyricsEditError(LyricsEditError.INVALID, message)
