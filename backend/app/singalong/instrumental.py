"""The copy of a track without its voice.

It stands beside the track (:mod:`app.library.audio_files`) and belongs to
it: same album, same gain, same lyrics, but another title and a disc of its
own, so neither the library server nor Ownify takes it for the track.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import mutagen
from mutagen.flac import FLAC

from app.audio.cover_embedder import embedded_picture, write_picture
from app.audio.replaygain import copy_gain
from app.library.audio_files import INSTRUMENTAL_DISC, instrumental_of
from app.lyrics.word_files import LYRICS_SUFFIXES, copy_to_instrumental
from app.pipeline.audio_format import read_audio_format
from app.pipeline.file_tags_writer import (
    hidden_copy_of,
    sync_to_disk,
    take_mode_and_owner,
)
from app.pipeline.identity_tags import read_identity, write_identity

logger = logging.getLogger(__name__)

TITLE_SUFFIX = " (Instrumental)"
_DISC_NAME = "Instrumental"
# what names the recording, which this is not
_OF_THE_RECORDING = (
    "musicbrainz_trackid",
    "musicbrainz_releasetrackid",
    "titlesort",
    "tracktotal",
    "disctotal",
)
# how far its length may be off
_TOLERANCE_SECONDS = 0.5


class InstrumentalError(Exception):
    """The file cannot be the instrumental of the track; nothing changed."""


def hidden_beside(track: Path) -> Path:
    """Where a new instrumental waits: the server does not see it there."""
    target = instrumental_of(track)
    return hidden_copy_of(target)


def place_instrumental(track: Path, new: Path) -> Path:
    """Give ``new`` (:func:`hidden_beside`) the tags of ``track`` and its place.

    Blocking.

    Raises:
        InstrumentalError: not a FLAC file, or one of another length.
        OSError: it cannot be written.
    """
    try:
        _check(track, new)
        _tag(track, new)
    except (mutagen.MutagenError, ValueError) as error:
        raise InstrumentalError(str(error)) from error
    take_mode_and_owner(track, new)
    sync_to_disk(new)
    target = instrumental_of(track)
    os.replace(new, target)
    copy_to_instrumental(track)
    return target


def _check(track: Path, new: Path) -> None:
    found = read_audio_format(str(new))
    if found is None or found.codec != "flac":
        raise ValueError("the instrumental is not a FLAC file")
    lengths = [float(mutagen.File(path).info.length) for path in (track, new)]
    if abs(lengths[0] - lengths[1]) > _TOLERANCE_SECONDS:
        raise ValueError(
            f"the instrumental has {lengths[1]:.1f} s instead of {lengths[0]:.1f} s"
        )


def _tag(track: Path, new: Path) -> None:
    identity = read_identity(str(track))
    for name in _OF_THE_RECORDING:
        identity.pop(name, None)
    title = (identity.get("title") or [track.stem])[0]
    identity["title"] = [f"{title}{TITLE_SUFFIX}"]
    identity["discnumber"] = [str(INSTRUMENTAL_DISC)]
    identity["discsubtitle"] = [_DISC_NAME]
    audio = FLAC(new)
    audio.delete()
    audio.clear_pictures()
    audio.save()
    write_identity(str(new), identity)
    # as loud as the original
    copy_gain(str(track), new)
    picture = embedded_picture(str(track))
    if picture is not None:
        write_picture(str(new), *picture)


def remove_instrumental(track: Path) -> bool:
    """Remove the instrumental of ``track`` with its lyrics; whether it is gone.

    Blocking.
    """
    copy = instrumental_of(track)
    gone = True
    # the music last: what is left can be removed again
    for path in (*(copy.with_suffix(suffix) for suffix in LYRICS_SUFFIXES), copy):
        try:
            path.unlink(missing_ok=True)
        except OSError as error:
            logger.warning("cannot delete %s: %s", path, error)
            gone = False
    return gone
