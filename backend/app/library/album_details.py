"""What the requests know about an album page: formats and lyrics of its songs.

Pure functions over the catalog's DTOs and the track rows; the reads live in
:mod:`app.library.album_quality`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.db.lyrics_statuses import LYRICS_SYNCED
from app.db.models import Track
from app.library.names import fold
from app.pipeline.audio_format import AudioFormat

_LOSSLESS_SUFFIXES = frozenset({"flac", "wav", "aiff", "wv", "ape", "alac"})
_CODEC_OF_SUFFIX = {"ogg": "vorbis", "wv": "wavpack", "aif": "aiff"}


def song_format(source: Mapping[str, Any]) -> AudioFormat | None:
    """The format Navidrome reports for a song (a raw Subsonic entry)."""
    suffix = str(source.get("suffix") or "").lower()
    if not suffix:
        return None
    depth = _positive(source.get("bitDepth"))
    # an .m4a file is lossless only when it states a bit depth
    if suffix == "m4a":
        codec = "alac" if depth else "aac"
    else:
        codec = _CODEC_OF_SUFFIX.get(suffix, suffix)
    lossless = codec in _LOSSLESS_SUFFIXES or codec in {"wavpack", "aiff"}
    return AudioFormat(
        codec=codec,
        lossless=lossless,
        bit_depth=depth,
        sample_rate=_positive(source.get("samplingRate")),
        bitrate_kbps=_positive(source.get("bitRate")),
    )


def _positive(value: Any) -> int | None:
    return value if isinstance(value, int) and value > 0 else None


def track_format(track: Track) -> str | None:
    """The label of a track row's format; ``None`` when it was never read."""
    if not track.codec:
        return None
    return AudioFormat(
        codec=track.codec,
        lossless=not track.lossy,
        bit_depth=track.bit_depth,
        sample_rate=track.sample_rate,
        bitrate_kbps=track.bitrate_kbps,
    ).label()


class TrackLookup:
    """The track rows of an album by position, then by title.

    ``tracks`` come in order of preference: the first row of a position wins.
    """

    def __init__(self, tracks: Sequence[Track]) -> None:
        self._by_position: dict[tuple[int, int], Track] = {}
        self._by_title: dict[str, Track] = {}
        for track in tracks:
            if track.track_number:
                position = (track.disc_number or 1, track.track_number)
                self._by_position.setdefault(position, track)
            self._by_title.setdefault(fold(track.title), track)

    def find(self, song: Mapping[str, Any]) -> Track | None:
        """The row of a catalog song (its DTO)."""
        number = song.get("track_number")
        if number:
            found = self._by_position.get((song.get("disc_number") or 1, number))
            if found is not None:
                return found
        return self._by_title.get(fold(song.get("title")))


def describe_songs(
    songs: Sequence[Mapping[str, Any]], tracks: Sequence[Track]
) -> list[dict[str, Any]]:
    """The songs with the format and lyrics state of their track rows."""
    lookup = TrackLookup(tracks)
    described: list[dict[str, Any]] = []
    for song in songs:
        track = lookup.find(song)
        described.append(
            {
                **song,
                "format": (track_format(track) if track else None)
                or song.get("format"),
                "lyrics_status": track.lyrics_status if track else None,
                "source_language": track.source_language if track else None,
                "synced": track.lyrics_kind == LYRICS_SYNCED
                if track and track.lyrics_kind
                else None,
            }
        )
    return described
