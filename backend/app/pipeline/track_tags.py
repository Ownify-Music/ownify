"""Fill the missing basic tags of an imported audio file.

Files an extension imports may arrive without tags or with only part of
them; Navidrome then files them
under "Unknown Artist" / "Unknown Album" and the lyrics search has no title
to look for. :func:`fill_missing_tags` writes title, artist, album artist,
album, track and disc numbers through ``mutagen``'s easy interface (the same
keys for FLAC, Ogg Vorbis/Opus, MP3 and MP4) — only the keys the file does
not have yet; a value already in the file is never replaced. Metadata only:
the audio stream is never touched.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass

import mutagen

from app.pipeline.file_tags_writer import writable

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TrackTags:
    """What a file should say about itself (``None`` = unknown)."""

    title: str | None = None
    artist: str | None = None
    album_artist: str | None = None
    album: str | None = None
    track_number: int | None = None
    disc_number: int | None = None


def _wanted(tags: TrackTags) -> dict[str, str]:
    """The easy-tag keys and values to make sure of."""
    pairs = {
        "title": tags.title,
        "artist": tags.artist,
        "albumartist": tags.album_artist,
        "album": tags.album,
        "tracknumber": str(tags.track_number) if tags.track_number else None,
        "discnumber": str(tags.disc_number) if tags.disc_number else None,
    }
    return {
        key: value.strip() for key, value in pairs.items() if value and value.strip()
    }


def _has(audio: object, key: str, is_wrong: Callable[[str], bool]) -> bool:
    """Whether the file already holds a non-blank, right value for ``key``."""
    try:
        values = audio[key]  # type: ignore[index]
    except (KeyError, ValueError, TypeError):
        return False
    return any(str(value).strip() and not is_wrong(str(value)) for value in values)


def _write(path: str, values: dict[str, str]) -> None:
    audio = mutagen.File(path, easy=True)
    if audio.tags is None:
        audio.add_tags()
    for key, value in values.items():
        audio[key] = value
    audio.save()


def fill_missing_tags(
    path: str, tags: TrackTags, is_wrong: Callable[[str], bool] = lambda _: False
) -> list[str]:
    """Write the keys of ``tags`` that ``path`` lacks; the keys written.

    A value for which ``is_wrong`` answers true counts as missing.

    Blocking — call it on a worker thread. An unreadable or unsupported
    file is left as it is (logged), never an error for the caller.
    """
    wanted = _wanted(tags)
    if not wanted:
        return []
    try:
        audio = mutagen.File(path, easy=True)
        if audio is None:
            logger.info("not tagging %s: unknown format", path)
            return []
        missing = {
            key: value
            for key, value in wanted.items()
            if not _has(audio, key, is_wrong)
        }
        if missing:
            with writable(path) as target:
                _write(target, missing)
        return list(missing)
    except Exception as error:  # noqa: BLE001 - tags never break an import
        logger.warning("could not write the tags of %s: %s", path, error)
        return []
