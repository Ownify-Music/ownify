"""The lyrics file a track owns: found on disk, replaced, removed.

A track has at most one, ``.ttml`` or ``.txt``, beside its audio file; an
archive may have brought an ``.lrc``.
"""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path
from typing import NamedTuple

from app.core.journal import record
from app.db.lyrics_statuses import LYRICS_PLAIN, LYRICS_SYNCED
from app.lyrics.lyrics_files import (
    PLAIN_SUFFIX,
    read_text_file,
    write_atomic,
)
from app.lyrics.lyrics_reader import read_content
from app.lyrics.word_files import (
    CHANGING,
    UNKNOWN,
    WORDS_SUFFIX,
    Languages,
    copy_to_instrumental,
    gather,
    lyrics_beside,
    read_words,
    remove_others,
    with_offset,
    write_lines,
)
from app.lyrics.word_lines import WordLine
from app.lyrics.word_lyrics import fitted, lines_of, parse_words

logger = logging.getLogger(__name__)


class StoredLyrics(NamedTuple):
    """The lyrics file a track has now."""

    path: str
    kind: str


def adopt_existing_lyrics(file_path: str) -> StoredLyrics | None:
    """Detect an already-present lyrics file for an audio path.

    A ``.ttml`` or ``.lrc`` (``synced``) comes before a ``.txt``
    (``plain``). This is the disk-level idempotency guard: an album that
    already carries lyrics is never re-fetched or re-translated by a new
    request. An ``.elrc`` alone becomes a ``.ttml``.
    """
    track = Path(file_path)
    found = lyrics_beside(track) or _from_words_alone(track)
    if found is None:
        return None
    plain = found.suffix == PLAIN_SUFFIX
    return StoredLyrics(str(found), LYRICS_PLAIN if plain else LYRICS_SYNCED)


def _from_words_alone(track: Path) -> Path | None:
    if not track.with_suffix(WORDS_SUFFIX).exists():
        return None
    lines = gather(track)
    if lines is None:
        return None
    try:
        return write_lines(track, lines)
    except OSError as error:
        logger.warning("no lyrics file made for %s: %s", track.name, error)
        return None


async def store_lyrics(
    old_path: str | None,
    track: Path,
    kind: str,
    content: str,
    words: str | None = None,
    languages: Languages = UNKNOWN,
) -> StoredLyrics:
    """Replace the lyrics of ``track`` on a worker thread; the file it has now.

    ``content`` is an LRC document or, for plain lyrics, their text. Times of
    words the track has already are kept for the new text, which makes it
    synced; ``words``, the ones that came with the lyrics, are for a track
    without any.
    """

    def _blocking() -> StoredLyrics:
        with CHANGING:
            lines = _with_words(track, kind, content, words)
            if lines:
                path = write_lines(track, lines, languages)
                record("file_written", what="lyrics", path=str(path))
                stored = StoredLyrics(str(path), LYRICS_SYNCED)
            else:
                path = track.with_suffix(PLAIN_SUFFIX)
                write_lyrics(str(path), content)
                remove_others(track, PLAIN_SUFFIX)
                stored = StoredLyrics(str(path), LYRICS_PLAIN)
            remove_stale_lyrics(old_path, stored.path)
            copy_to_instrumental(track)
            return stored

    return await asyncio.to_thread(_blocking)


def _with_words(
    track: Path, kind: str, content: str, words: str | None
) -> list[WordLine] | None:
    """The lines to be written with times; ``None``: the text has none."""
    shown = read_content(content.encode("utf-8"))
    if shown is None:
        return None
    if (own := read_words(track)) and (found := fitted(own, shown)):
        return found.lines
    if words and (found := fitted(parse_words(words), shown)) and found.original:
        return with_offset(found.lines, content)
    return with_offset(lines_of(shown), content) if kind == LYRICS_SYNCED else None


def remove_stale_lyrics(old_path: str | None, new_path: str) -> None:
    """Delete the previous lyrics file when the new target path differs.

    A track owns at most one lyrics file; switching kind (``.txt`` to
    ``.ttml`` or back) removes the old file so Navidrome never sees two
    candidates for the same basename. The guard never runs for adopted
    tracks: adoption returns before this helper is reached, so an
    existing, matching lyrics file is never deleted or rewritten.
    """
    if not old_path or old_path == new_path:
        return
    try:
        os.remove(old_path)
    except FileNotFoundError:
        return
    except OSError as error:
        logger.warning(
            "lyrics pipeline: failed to remove stale lyrics file %s: %s",
            old_path,
            error,
        )
        return
    logger.info(
        "lyrics pipeline: removed stale lyrics file %s (replaced by %s)",
        old_path,
        new_path,
    )


def write_lyrics(path: str, content: str) -> None:
    """Write ``content`` atomically, skipping writes when unchanged."""
    existing = read_text_file(path)
    if existing == content:
        return
    write_atomic(path, content.encode("utf-8"))
    record("file_written", what="lyrics", path=path)
