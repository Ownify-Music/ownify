"""Singing along: what a track has for it, and what a container adds.

The times of the words, a part of the lyrics file, and the instrumental beside
the track are made by whoever can (a module's container); here they are
checked, placed, read and removed.
Paths of a container are relative to the music folder and must belong to a
track some request knows.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Callable, Sequence
from enum import StrEnum
from pathlib import Path
from typing import NamedTuple

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.owners import may_change, requests_of_files
from app.db import repository
from app.db.lyrics_statuses import (
    LYRICS_SYNCED,
    LYRICS_TRANSLATED,
    LYRICS_TRANSLATED_LOW_QUALITY,
)
from app.db.models import Track
from app.library.audio_files import instrumental_of, is_instrumental, length_ms
from app.library.rescan import LibraryRescan
from app.lyrics.lrc import parse_lrc
from app.lyrics.lyrics_reader import read_lyrics
from app.lyrics.lyrics_service import LyricsService
from app.lyrics.word_files import (
    languages_of,
    lyrics_beside,
    read_words,
    remove_words,
    store_words,
)
from app.lyrics.word_lines import Word, WordLine, parted
from app.singalong.instrumental import (
    InstrumentalError,
    hidden_beside,
    place_instrumental,
    remove_instrumental,
)

logger = logging.getLogger(__name__)

# a file that says less than this about its length was changed meanwhile
_SAME_LENGTH_MS = 500
# far above a song in FLAC
MAX_FILE_BYTES = 1024 * 1024 * 1024


class Part(StrEnum):
    """What can be removed again."""

    WORDS = "words"
    INSTRUMENTAL = "instrumental"


class NotAllowedError(Exception):
    """Somebody else has the track, too."""


class Offer(NamedTuple):
    """What the page of a track says."""

    words: bool
    instrumental: bool
    may_remove: bool


class SungText(NamedTuple):
    """The original of a track's lyrics, a line per sung line."""

    language: str | None
    # the time of a line is ``None`` in plain lyrics
    lines: list[tuple[int | None, str]]


class Singalong:
    """Word lyrics and instrumentals of the library's tracks."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        music_dir: Path,
        lyrics: LyricsService,
        rescan: LibraryRescan,
        *,
        is_admin: Callable[[int], bool],
        on_changed: Callable[[], None] = lambda: None,
    ) -> None:
        self._session_factory = session_factory
        self._music_dir = music_dir
        self._lyrics = lyrics
        self._rescan = rescan
        self._is_admin = is_admin
        self._on_changed = on_changed

    # ─── For people ───────────────────────────────────────────────────────────

    async def offer(self, row: Track | None, telegram_user_id: int) -> Offer | None:
        """What there is to sing along with; ``None``: nothing."""
        if row is None or not row.file_path:
            return None
        path = Path(row.file_path)
        words, instrumental = await asyncio.to_thread(
            lambda: (read_words(path) is not None, instrumental_of(path).is_file())
        )
        if not words and not instrumental:
            return None
        return Offer(words, instrumental, await self._may(path, telegram_user_id))

    async def words(self, row: Track | None) -> list[WordLine]:
        """The word lyrics of a track; empty without them."""
        if row is None or not row.file_path:
            return []
        return await asyncio.to_thread(read_words, Path(row.file_path)) or []

    async def remove(
        self, row: Track | None, part: Part, telegram_user_id: int
    ) -> None:
        """Remove one of the two; nothing to remove is fine.

        Raises:
            NotAllowedError: only an administrator may.
        """
        if row is None or not row.file_path:
            return
        path = Path(row.file_path)
        if not await self._may(path, telegram_user_id):
            raise NotAllowedError
        if part is Part.WORDS:
            await asyncio.to_thread(remove_words, path)
            return
        await asyncio.to_thread(remove_instrumental, path)
        self._on_changed()
        await self._rescan.now()

    async def _may(self, path: Path, telegram_user_id: int) -> bool:
        requests = await requests_of_files(self._session_factory, [str(path)])
        return may_change(requests, telegram_user_id, self._is_admin)

    # ─── For containers ───────────────────────────────────────────────────────

    async def track(self, relative: str) -> Track | None:
        """The track of a path below the music folder."""
        path = self._music_dir / relative
        if ".." in path.parts or not path.is_relative_to(self._music_dir):
            return None
        async with self._session_factory() as session:
            rows = await repository.list_tracks_of_files(session, [str(path)])
        if not rows or not await asyncio.to_thread(path.is_file):
            return None
        return None if is_instrumental(path) else max(rows, key=_knows)

    async def original(self, track: Track) -> SungText | None:
        """What is sung: the original, without translations and readings."""
        found = await asyncio.to_thread(
            read_lyrics, track.lyrics_file_path, self._music_dir
        )
        lines: Sequence[tuple[int | None, str]]
        if found is None:
            return None
        if not found.bilingual and track.lyrics_status in (
            LYRICS_TRANSLATED,
            LYRICS_TRANSLATED_LOW_QUALITY,
        ):
            # the file shows only a translation
            lines = await self._found_again(track.id)
        else:
            lines = [(line.time_ms, line.text) for line in found.lines]
        sung = [(time_ms, parted(text)[0]) for time_ms, text in lines if text]
        return SungText(track.source_language, sung) if sung else None

    async def _found_again(self, track_id: int) -> list[tuple[int | None, str]]:
        result = await self._lyrics.original_of(track_id)
        if result is None:
            return []
        if result.kind == LYRICS_SYNCED:
            return [(line.time_ms, line.text) for line in parse_lrc(result.text)]
        return [(None, line.strip()) for line in result.text.splitlines()]

    async def take_words(
        self, track: Track, lines: Sequence[tuple[int, Sequence[Word]]], length: int
    ) -> bool:
        """Write the times of the words; whether they fit the track as it is.

        The lyrics get another file when they had one without such times.
        """
        path = Path(str(track.file_path))
        timed = [
            WordLine(time_ms, "".join(word.text for word in words).strip(), (*words,))
            for time_ms, words in lines
        ]

        languages = languages_of(track.source_language, track.translated_as)

        def write() -> tuple[Path | None, Path | None]:
            if abs(length_ms(path) - length) > _SAME_LENGTH_MS:
                return None, None
            return lyrics_beside(path), store_words(path, timed, languages)

        old, new = await asyncio.to_thread(write)
        if new is None:
            return False
        if old is not None and old != new:
            async with self._session_factory() as session:
                await repository.move_lyrics_file(session, str(old), str(new))
            # the player learns of a new file by looking
            await self._rescan.soon()
        return True

    async def take_instrumental(
        self, track: Track, chunks: AsyncIterator[bytes]
    ) -> None:
        """Place the copy without the voice beside its track.

        Raises:
            InstrumentalError: the file is not one.
            OSError: it cannot be written.
        """
        path = Path(str(track.file_path))
        new = hidden_beside(path)
        try:
            await self._receive(new, chunks)
            await asyncio.to_thread(place_instrumental, path, new)
        finally:
            await asyncio.to_thread(new.unlink, missing_ok=True)
        logger.info("%s has an instrumental now", path.name)
        self._on_changed()
        await self._rescan.soon()

    @staticmethod
    async def _receive(target: Path, chunks: AsyncIterator[bytes]) -> None:
        size = 0
        file = await asyncio.to_thread(open, target, "wb")
        try:
            async for chunk in chunks:
                size += len(chunk)
                if size > MAX_FILE_BYTES:
                    raise InstrumentalError("the file is too large")
                await asyncio.to_thread(file.write, chunk)
        finally:
            await asyncio.to_thread(file.close)


def _knows(row: Track) -> tuple[bool, int]:
    """Several requests may have the file: the one that knows its lyrics."""
    return bool(row.lyrics_file_path), row.id
