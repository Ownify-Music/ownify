"""The tags of an audio file in the library, as the scanner reads them.

``mutagen``'s easy interface gives the same keys for FLAC, Ogg, MP3 and MP4
files: artist, album artist, album, title, track and disc numbers, ISRC
(not in MP4 files). The format comes from :func:`read_audio_format`; a file
whose format cannot be read is not an audio file.
"""

from __future__ import annotations

import logging
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

import mutagen

from app.pipeline.audio_format import AudioFormat, read_audio_format

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FileTags:
    """What one audio file says about itself."""

    path: str
    format: AudioFormat
    title: str | None = None
    artist: str | None = None
    album_artist: str | None = None
    album: str | None = None
    track_number: int | None = None
    disc_number: int | None = None
    duration: int | None = None
    isrc: str | None = None


def _first(tags: object, key: str) -> str | None:
    """The first non-blank value of an easy tag, stripped."""
    try:
        values = tags[key]  # type: ignore[index]
    except (KeyError, TypeError, ValueError):
        return None
    for value in values if isinstance(values, list) else [values]:
        text = str(value).strip()
        if text:
            return text
    return None


def _number(raw: str | None) -> int | None:
    """``3`` of ``"3"`` or ``"3/12"``; ``None`` when absent or not a number."""
    if raw is None:
        return None
    try:
        number = int(raw.split("/")[0].strip())
    except ValueError:
        return None
    return number if number > 0 else None


def read_file_tags(path: str) -> FileTags | None:
    """The tags and format of ``path``; ``None`` when it is not audio.

    Blocking — call it on a worker thread.
    """
    audio_format = read_audio_format(path)
    if audio_format is None:
        return None
    try:
        audio = mutagen.File(path, easy=True)
    except Exception as error:  # noqa: BLE001 - corrupt or unsupported tags
        logger.warning("could not read the tags of %s: %s", path, error)
        audio = None
    tags = getattr(audio, "tags", None)
    length = getattr(getattr(audio, "info", None), "length", None)
    # ``tags`` may be None (no tag block): ``_first`` then answers None
    isrc = _first(tags, "isrc")
    return FileTags(
        path=path,
        format=audio_format,
        title=_first(tags, "title"),
        artist=_first(tags, "artist"),
        album_artist=_first(tags, "albumartist") or _first(tags, "album_artist"),
        album=_first(tags, "album"),
        track_number=_number(_first(tags, "tracknumber")),
        disc_number=_number(_first(tags, "discnumber")),
        duration=round(length) if length else None,
        isrc=isrc.upper() if isrc else None,
    )


def most_common(values: Iterable[str | None]) -> str | None:
    """What most files of a folder say; ``None`` when none says anything."""
    counts = Counter(value for value in values if value)
    return counts.most_common(1)[0][0] if counts else None
