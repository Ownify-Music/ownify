"""Which files of the library are music, and which of them are copies.

An instrumental stands beside its track as ``<track> [Instrumental].flac``.
It has no row in the database: the name, and the track beside it, tell what
it is.
"""

from __future__ import annotations

import os
from pathlib import Path

import mutagen

AUDIO_SUFFIXES = frozenset(
    {
        ".flac",
        ".mp3",
        ".m4a",
        ".mp4",
        ".ogg",
        ".oga",
        ".opus",
        ".wav",
        ".aif",
        ".aiff",
        ".wv",
        ".ape",
    }
)
INSTRUMENTAL_MARK = " [Instrumental]"
INSTRUMENTAL_SUFFIX = ".flac"
# instrumentals stand on a disc of their own, after every real one: a track
# is recognized by its position, and theirs must not be the original's
INSTRUMENTAL_DISC = 99


def instrumental_of(track: Path) -> Path:
    """Where the instrumental of ``track`` is, or would be."""
    return track.with_name(f"{track.stem}{INSTRUMENTAL_MARK}{INSTRUMENTAL_SUFFIX}")


def is_instrumental(path: Path) -> bool:
    """Whether ``path`` is the instrumental of a track beside it (blocking)."""
    if path.suffix.lower() != INSTRUMENTAL_SUFFIX:
        return False
    name = path.stem.removesuffix(INSTRUMENTAL_MARK)
    return name != path.stem and any(
        path.with_name(name + suffix).exists() for suffix in AUDIO_SUFFIXES
    )


def length_ms(path: Path) -> int:
    """How long an audio file plays; ``0`` when it does not tell (blocking)."""
    try:
        return round(mutagen.File(os.fspath(path)).info.length * 1000)
    except (mutagen.MutagenError, OSError, AttributeError):
        return 0
