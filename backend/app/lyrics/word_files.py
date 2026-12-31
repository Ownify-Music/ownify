"""The lyrics beside a track: one file that has everything.

Synced lyrics are a ``.ttml``: the lines, the times of their words, the
translation and the reading. Plain ones are a ``.txt``. An archive, or an
earlier version, may have left an ``.lrc`` and the times of its words in an
``.elrc``; they are read, and become a ``.ttml`` when they are written anew.

Everything here blocks.
"""

from __future__ import annotations

import logging
import re
import threading
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import replace
from pathlib import Path
from typing import NamedTuple

from app.library.audio_files import instrumental_of, length_ms
from app.lyrics.language import normalize_language_code
from app.lyrics.lyrics_files import (
    LRC_SUFFIX,
    PLAIN_SUFFIX,
    SYNCED_SUFFIX,
    write_atomic,
)
from app.lyrics.lyrics_reader import (
    ReadLyrics,
    read_content,
    read_file,
    read_lyrics,
)
from app.lyrics.ttml import Document, is_ttml, parse_ttml, serialize_ttml
from app.lyrics.word_lines import Word, WordLine
from app.lyrics.word_lyrics import (
    fitted,
    lines_of,
    parse_words,
    serialize_words,
    with_readings,
)

logger = logging.getLogger(__name__)

WORDS_SUFFIX = ".elrc"
# every file of lyrics a track can have beside it; the first one there counts
LYRICS_SUFFIXES = (SYNCED_SUFFIX, LRC_SUFFIX, PLAIN_SUFFIX, WORDS_SUFFIX)

_OFFSET_RE = re.compile(r"^\s*\[offset:\s*([+-]?\d{1,6})\s*\]", re.I | re.M)

#: Held while a lyrics file is read, changed and written back.
CHANGING = threading.RLock()


class Languages(NamedTuple):
    """What the lines are sung in and translated to, as far as it is known."""

    original: str | None = None
    translation: str | None = None


UNKNOWN = Languages()


def languages_of(source_language: str | None, translated_as: str | None) -> Languages:
    """The languages a track's row knows (``translated_as``: ``language:mode``)."""
    return Languages(source_language, (translated_as or "").partition(":")[0] or None)


# ─── Reading ──────────────────────────────────────────────────────────────────


def lyrics_beside(track: Path) -> Path | None:
    """The lyrics file of a track, whatever its kind."""
    return next(
        (
            path
            for suffix in (SYNCED_SUFFIX, LRC_SUFFIX, PLAIN_SUFFIX)
            if (path := track.with_suffix(suffix)).exists()
        ),
        None,
    )


def read_document(track: Path) -> Document | None:
    """The TTML beside ``track``."""
    path = track.with_suffix(SYNCED_SUFFIX)
    data = read_file(str(path), path.parent)
    if data is None:
        return None
    content = data.decode("utf-8", errors="replace")
    try:
        return parse_ttml(content) if is_ttml(content) else None
    except ValueError as error:
        logger.warning("%s cannot be read: %s", path.name, error)
        return None


def read_words(track: Path) -> list[WordLine] | None:
    """The lyrics of ``track`` when words of them have times."""
    document = read_document(track)
    if document is not None:
        return document.lines if document.has_words else None
    path = track.with_suffix(WORDS_SUFFIX)
    data = read_file(str(path), path.parent)
    if data is None:
        return None
    lines = with_readings(parse_words(data.decode("utf-8", errors="replace")))
    return lines if any(line.words for line in lines) else None


# ─── Writing ──────────────────────────────────────────────────────────────────


def write_lines(
    track: Path,
    lines: Sequence[WordLine],
    languages: Languages = UNKNOWN,
    *,
    length: int | None = None,
    keep_others: bool = False,
) -> Path:
    """Write the synced lyrics of ``track``, in the place of any other file.

    Raises:
        OSError: they cannot be written; the old ones are still there.
    """
    language, translation_language = (
        normalize_language_code(code) if code else None for code in languages
    )
    if not any(line.translation for line in lines):
        # the file shows one text: the translation, if it was translated
        language = translation_language or language
    path = track.with_suffix(SYNCED_SUFFIX)
    _write(
        path,
        serialize_ttml(
            lines,
            language=language,
            translation_language=translation_language,
            length_ms=length or length_ms(track),
        ),
    )
    if not keep_others:
        remove_others(track, SYNCED_SUFFIX)
    return path


def remove_others(track: Path, kept: str) -> None:
    """Leave one lyrics file: the one with the suffix ``kept``."""
    for suffix in LYRICS_SUFFIXES:
        if suffix != kept:
            _remove(track.with_suffix(suffix))


def store_words(
    track: Path,
    lines: Sequence[WordLine],
    languages: Languages = UNKNOWN,
) -> Path | None:
    """Put the times of the words into the lyrics of ``track``.

    The lyrics file with them; ``None`` when they do not fit it.
    """
    with CHANGING:
        shown = _shown(track)
        found = fitted(lines, shown) if shown is not None else None
        if found is None:
            return None
        document = read_document(track)
        if document is not None and document.bilingual:
            languages = Languages(
                languages.original or document.language,
                languages.translation or document.translation_language,
            )
        try:
            path = write_lines(track, found.lines, languages)
        except OSError as error:
            logger.warning(
                "the word times of %s were not written: %s", track.name, error
            )
            return None
        copy_to_instrumental(track)
        return path


def remove_words(track: Path) -> None:
    """Remove the times of the words from a track and its instrumental."""
    with CHANGING:
        document = read_document(track)
        if document is not None and document.has_words:
            lines = [
                WordLine(line.time_ms, line.text, (), line.translation, line.reading)
                for line in document.lines
            ]
            languages = Languages(document.language, document.translation_language)
            try:
                write_lines(track, lines, languages)
            except OSError as error:
                logger.warning(
                    "the word times of %s were not removed: %s", track.name, error
                )
        _remove(track.with_suffix(WORDS_SUFFIX))
        copy_to_instrumental(track)


# ─── After a change ───────────────────────────────────────────────────────────


def follow_lyrics(track: Path) -> None:
    """Bring what stands beside the lyrics in line with them after a change.

    ``track`` may be the track or its lyrics file. Word times in a file of
    their own say what the ``.lrc`` or ``.txt`` says, or go.
    """
    if track.with_suffix(WORDS_SUFFIX).exists():
        shown, lines = _shown(track), read_words(track)
        found = fitted(lines, shown) if lines is not None and shown else None
        if found is not None and not track.with_suffix(SYNCED_SUFFIX).exists():
            try:
                _write(track.with_suffix(WORDS_SUFFIX), serialize_words(found.lines))
            except OSError as error:
                logger.warning(
                    "the word times of %s were not written: %s", track.name, error
                )
        else:
            logger.info("the word times of %s no longer fit its lyrics", track.name)
            _remove(track.with_suffix(WORDS_SUFFIX))
    copy_to_instrumental(track)


def copy_to_instrumental(track: Path) -> None:
    """Give the instrumental of ``track``, if it has one, the same lyrics."""
    instrumental = instrumental_of(track)
    if instrumental == track or not instrumental.exists():
        return
    for suffix in LYRICS_SUFFIXES:
        source, target = track.with_suffix(suffix), instrumental.with_suffix(suffix)
        try:
            if source.exists():
                data = source.read_bytes()
                if not target.exists() or target.read_bytes() != data:
                    write_atomic(str(target), data)
            else:
                target.unlink(missing_ok=True)
        except OSError as error:
            logger.warning("%s was not brought up to date: %s", target.name, error)


# ─── What was there before ────────────────────────────────────────────────────


def gather(track: Path) -> list[WordLine] | None:
    """The synced lyrics of the ``.lrc``, ``.elrc`` or both beside ``track``.

    ``None`` when no line there has a time.
    """
    words = read_words(track)
    for suffix in (LRC_SUFFIX, PLAIN_SUFFIX):
        path = track.with_suffix(suffix)
        data = read_file(str(path), path.parent)
        if data is None:
            continue
        content = data.decode("utf-8", errors="replace")
        own = from_lrc(content) if suffix == LRC_SUFFIX else []
        shown = read_lyrics(str(path), path.parent)
        found = fitted(words, shown) if words and shown else None
        if found is not None and not any(line.words for line in own):
            return found.lines
        return own or None
    return words


def from_lrc(content: str) -> list[WordLine]:
    """The lines of an ``.lrc``, whichever way it is written.

    The translation stands behind the original (``Original / Translated``) or
    on a line of its own with the same time.
    """
    return with_offset(_lines_of_lrc(content), content)


def with_offset(lines: list[WordLine], content: str) -> list[WordLine]:
    """The lines at the times a header of ``content`` moves them to."""
    offset = _offset_of(content)
    if not offset:
        return lines
    return [
        replace(
            line,
            time_ms=max(0, line.time_ms - offset),
            words=tuple(
                Word(
                    max(0, word.start_ms - offset),
                    max(0, word.end_ms - offset),
                    word.text,
                )
                for word in line.words
            ),
        )
        for line in lines
    ]


def _lines_of_lrc(content: str) -> list[WordLine]:
    lines = parse_words(content)
    sung = [line for line in lines if line.text]
    under = sum(line.translation is not None for line in sung)
    if any(line.words for line in lines) or under * 2 > len(sung):
        return with_readings(lines)
    shown = read_content(content.encode("utf-8"))
    return lines_of(shown) if shown is not None else []


def _offset_of(content: str) -> int:
    """By how much a header says the lines come sooner than their times."""
    match = _OFFSET_RE.search(content)
    return int(match[1]) if match else 0


# ─── Files ────────────────────────────────────────────────────────────────────


def _shown(track: Path) -> ReadLyrics | None:
    path = lyrics_beside(track)
    return read_lyrics(str(path), path.parent) if path is not None else None


def _write(path: Path, content: str) -> None:
    data = content.encode("utf-8")
    with suppress(FileNotFoundError):
        if path.read_bytes() == data:
            return
    write_atomic(str(path), data)


def _remove(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as error:
        logger.warning("cannot remove %s: %s", path, error)
