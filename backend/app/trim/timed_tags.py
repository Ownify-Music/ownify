"""Tags of a trimmed file: everything the old file had, with right times.

Lyrics inside the tags move with the cut. What tells of the uncut length is
left out: a player would end the song too early or look for a chapter that is
not there any more.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import mutagen
from mutagen.flac import FLAC
from mutagen.id3 import ID3, ID3NoHeaderError
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4

from app.lyrics.lrc_shift import GRACE_MS, shift_lrc

# compared without case, for free-form names of every format
_OF_THE_OLD_LENGTH = ("cuesheet", "itunsmpb", "length", "tlen")
_LYRICS = ("lyrics", "unsyncedlyrics", "syncedlyrics")
# ID3: length, table of contents, chapters, tempo and event times, seeking
_ID3_OF_THE_OLD_LENGTH = (
    "TLEN",
    "CTOC",
    "CHAP",
    "SYTC",
    "ETCO",
    "MLLT",
    "SEEK",
    "ASPI",
)
_MILLISECONDS = 2


def copy_tags(source: Path, target: Path, start_ms: int, length_ms: int) -> None:
    """Give ``target``, cut out of ``source``, all its tags and pictures.

    Blocking.

    Raises:
        mutagen.MutagenError, OSError: a file cannot be read or written.
        ValueError: a type of file that is never cut.
    """
    old, new = mutagen.File(source), mutagen.File(target)
    if isinstance(old, MP3):
        _copy_id3(source, target, start_ms, length_ms)
    elif isinstance(old, MP4) and isinstance(new, MP4):
        _copy_mp4(old, new, start_ms, length_ms)
    elif old is not None and new is not None and type(old) is type(new):
        _copy_comments(old, new, start_ms, length_ms)
    else:
        raise ValueError(f"cannot copy the tags of {source.name}")


def _is_of_the_old_length(name: str) -> bool:
    return name.rsplit(":", 1)[-1].strip().casefold() in _OF_THE_OLD_LENGTH


def _copy_id3(source: Path, target: Path, start_ms: int, length_ms: int) -> None:
    try:
        tags = ID3(source)
    except ID3NoHeaderError:
        return
    for name in _ID3_OF_THE_OLD_LENGTH:
        tags.delall(name)
    for frame in [*tags.getall("TXXX"), *tags.getall("COMM")]:
        if _is_of_the_old_length(frame.desc):
            tags.pop(frame.HashKey, None)
    for frame in tags.getall("USLT"):
        frame.text = shift_lrc(frame.text, start_ms, length_ms)
    for frame in tags.getall("SYLT"):
        if frame.format != _MILLISECONDS:  # counted in frames of the old file
            tags.pop(frame.HashKey, None)
            continue
        frame.text = [
            (text, max(0, time - start_ms))
            for text, time in frame.text
            if start_ms - GRACE_MS <= time < start_ms + length_ms
        ]
    tags.save(target)


def _copy_mp4(old: MP4, new: MP4, start_ms: int, length_ms: int) -> None:
    if new.tags is None:
        new.add_tags()
    new.tags.clear()
    for name, value in (old.tags or {}).items():
        if _is_of_the_old_length(name):
            continue
        new.tags[name] = (
            _shifted(value, start_ms, length_ms) if name == "\xa9lyr" else value
        )
    new.save()


def _copy_comments(
    old: mutagen.FileType, new: mutagen.FileType, start_ms: int, length_ms: int
) -> None:
    """Vorbis comments: FLAC, Ogg Vorbis, Opus."""
    if new.tags is None:
        new.add_tags()
    new.tags.clear()
    for name in dict.fromkeys(key.lower() for key, _ in old.tags or ()):
        if _is_of_the_old_length(name):
            continue
        values = old.tags[name]
        new.tags[name] = (
            _shifted(values, start_ms, length_ms) if name in _LYRICS else values
        )
    if isinstance(old, FLAC) and isinstance(new, FLAC):
        new.clear_pictures()
        for picture in old.pictures:
            new.add_picture(picture)
    new.save()


def _shifted(values: Iterable[str], start_ms: int, length_ms: int) -> list[str]:
    return [shift_lrc(str(value), start_ms, length_ms) for value in values]
