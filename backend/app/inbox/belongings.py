"""The lyrics and covers an owner's files bring along.

What somebody collected or corrected by hand is worth more than what a
search finds: a lyrics file beside the song, or lyrics inside it, become the
lyrics file of the library, which the lyrics pipeline takes as it is. Nothing
that is in the library already is replaced.
"""

from __future__ import annotations

import filecmp
import logging
import os
from collections.abc import Iterable
from contextlib import suppress
from pathlib import Path

import mutagen
from mutagen.id3 import ID3
from mutagen.mp4 import MP4

from app.audio.cover_embedder import embedded_picture, folder_cover, image_type
from app.core.untrusted_files import read_regular_file
from app.inbox.placing import has_audio
from app.lyrics.lrc import LrcLine, parse_lrc, serialize_lrc
from app.lyrics.lyrics_files import as_text
from app.lyrics.ttml import is_ttml, parse_ttml
from app.lyrics.word_files import LYRICS_SUFFIXES, from_lrc, write_lines
from app.lyrics.word_lyrics import has_word_times

logger = logging.getLogger(__name__)

_MAX_LYRICS_BYTES = 1024 * 1024
# in this order
_LYRICS_SUFFIXES = (".ttml", ".elrc", ".lrc", ".txt")
_MAX_COVER_BYTES = 30 * 1024 * 1024
_LYRICS_KEYS = ("syncedlyrics", "lyrics", "unsyncedlyrics", "unsynced lyrics")
# SYLT frames that count milliseconds
_MILLISECONDS = 2


# ─── Lyrics ───────────────────────────────────────────────────────────────────


def lyrics_beside(source: Path) -> Path | None:
    """The lyrics file with the name of the song, the one that says most."""
    try:
        by_suffix = {
            path.suffix.lower(): path
            for path in source.parent.iterdir()
            if path.stem == source.stem and path.suffix.lower() in _LYRICS_SUFFIXES
        }
    except OSError:
        return None
    return next(
        (by_suffix[suffix] for suffix in _LYRICS_SUFFIXES if suffix in by_suffix), None
    )


def read_lyrics(source: Path) -> str | None:
    """The lyrics that came with a song: beside it, else inside it (blocking)."""
    beside = lyrics_beside(source)
    if beside is not None:
        text = _text_of(beside)
        if text:
            return text
    try:
        return _tidy(_lyrics_inside(source))
    except Exception as error:  # noqa: BLE001 - whatever a broken tag raises
        logger.warning("inbox: the lyrics inside %s cannot be read: %s", source, error)
        return None


def _text_of(path: Path) -> str | None:
    try:
        raw = read_regular_file(path, _MAX_LYRICS_BYTES)
    except OSError as error:
        logger.warning("inbox: %s cannot be read: %s", path, error)
        return None
    if raw is None:
        return None
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return _tidy(raw.decode("utf-16", errors="replace"))
    for encoding in ("utf-8-sig", "cp1251"):
        with suppress(UnicodeDecodeError):
            return _tidy(raw.decode(encoding))
    return None


def _tidy(text: str | None) -> str | None:
    if text is None:
        return None
    lines = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    return lines.strip() or None


def _lyrics_inside(source: Path) -> str | None:
    audio = mutagen.File(source)
    tags = getattr(audio, "tags", None)
    if tags is None:
        return None
    if isinstance(tags, ID3):
        return _of_id3(tags)
    if isinstance(audio, MP4):
        return "\n".join(tags.get("\xa9lyr") or []) or None
    for key in _LYRICS_KEYS:
        with suppress(KeyError, ValueError):
            text = "\n".join(str(value) for value in tags[key])
            if text.strip():
                return text
    return None


def _of_id3(tags: ID3) -> str | None:
    for frame in tags.getall("SYLT"):
        if frame.format == _MILLISECONDS and frame.text:
            lines = [LrcLine(int(at), str(text).strip()) for text, at in frame.text]
            return serialize_lrc(sorted(lines, key=lambda line: line.time_ms))
    for frame in tags.getall("USLT"):
        if str(frame.text).strip():
            return str(frame.text)
    return None


def write_lyrics(text: str, song: Path) -> Path | None:
    """Put lyrics beside a song of the library; ``None`` when it has some."""
    if any(song.with_suffix(suffix).exists() for suffix in LYRICS_SUFFIXES):
        return None
    if is_ttml(text):
        if _has_times(text):
            # with everything somebody else's tool wrote into it
            target = song.with_suffix(".ttml")
            _write(target, f"{text}\n".encode())
            return target
        text = as_text(text)
    if has_word_times(text) or len(parse_lrc(text)) > 1:
        return write_lines(song, from_lrc(text))
    target = song.with_suffix(".txt")
    _write(target, f"{text.rstrip()}\n".encode())
    return target


def _has_times(text: str) -> bool:
    try:
        return parse_ttml(text).timed
    except ValueError:
        return False


# ─── Covers ───────────────────────────────────────────────────────────────────


def bring_cover(sources: Iterable[Path], folder: Path) -> Path | None:
    """Give an album's folder the cover its files came with (blocking).

    The picture beside the files, else the one inside the first that has one.
    """
    if folder_cover(folder) is not None:
        return None
    files = list(sources)
    data = _cover_beside(files) or _cover_inside(files)
    if data is None:
        return None
    suffix = ".png" if image_type(data) == "image/png" else ".jpg"
    target = folder / f"cover{suffix}"
    _write(target, data)
    return target


def _cover_beside(files: Iterable[Path]) -> bytes | None:
    for folder in dict.fromkeys(file.parent for file in files):
        cover = folder_cover(folder)
        if cover is None:
            continue
        with suppress(OSError):
            data = read_regular_file(cover, _MAX_COVER_BYTES)
            if data and image_type(data):
                return data
    return None


def _cover_inside(files: Iterable[Path]) -> bytes | None:
    for file in files:
        try:
            picture = embedded_picture(str(file))
        except Exception as error:  # noqa: BLE001 - whatever a broken tag raises
            logger.info("inbox: no picture read from %s: %s", file, error)
            continue
        if picture is not None:
            return picture[0]
    return None


def _write(target: Path, data: bytes) -> None:
    hidden = target.with_name(f".lyrics-{target.name}.tmp")
    try:
        hidden.write_bytes(data)
        hidden.chmod(0o644)
        os.replace(hidden, target)
    finally:
        hidden.unlink(missing_ok=True)


def remove_used_cover(source: Path, library: Path) -> None:
    """After a move: delete the picture beside the files the library has now.

    Only a picture that is byte for byte the library's, and only when no
    audio is left beside it.
    """
    cover, taken = folder_cover(source), folder_cover(library)
    if cover is None or taken is None or has_audio(source):
        return
    with suppress(OSError):
        if filecmp.cmp(cover, taken, shallow=False):
            cover.unlink()
