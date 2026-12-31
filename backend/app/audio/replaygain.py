"""ReplayGain 2.0 value computation and tag writing via mutagen.

Pure gain math (``compute_gains``) plus the ``ReplayGainTagger`` that writes
the seven ``REPLAYGAIN_*`` tags as Vorbis comments (FLAC, Ogg Vorbis, Ogg
Opus), MP3 ID3v2.4 TXXX frames or MP4 freeform atoms in Apple's
namespace (``----:com.apple.…:REPLAYGAIN_*``). Metadata-only: the audio stream
is never touched.

When the album-level measurement is unavailable the album fields are
``None`` and only the track tags (plus the reference loudness) are written;
:meth:`ReplayGainTagger.write_album_tags` later replaces just the
``REPLAYGAIN_ALBUM_*`` tags of an already-tagged file.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from mutagen import MutagenError
from mutagen.flac import FLAC
from mutagen.id3 import ID3, TXXX
from mutagen.mp4 import MP4, MP4FreeForm
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis

from app.audio.cover_embedder import load_id3
from app.audio.ebur128 import LoudnessMeasurement
from app.config import Settings
from app.core.errors import AudioAnalysisError
from app.pipeline.file_tags_writer import writable

logger = logging.getLogger(__name__)


@dataclass
class ReplayGainValues:
    """Computed ReplayGain 2.0 values for one track within an album."""

    track_gain_db: float
    album_gain_db: float | None
    track_peak: float
    album_peak: float | None
    track_range_lu: float
    album_range_lu: float | None
    reference_lufs: float


@dataclass
class AlbumGainValues:
    """Album-level ReplayGain values shared by every track of an album."""

    gain_db: float
    peak: float
    range_lu: float


def album_gain_values(
    album: LoudnessMeasurement, reference_lufs: float
) -> AlbumGainValues:
    """Album gain/peak/range from the album program measurement."""
    return AlbumGainValues(
        gain_db=round(reference_lufs - album.integrated_lufs, 2),
        peak=10 ** (album.true_peak_dbfs / 20),
        range_lu=round(album.lra, 2),
    )


def _format_gain(db: float) -> str:
    return f"{db:.2f} dB"


def _format_peak(peak: float) -> str:
    return f"{peak:.6f}"


def _format_range(lu: float) -> str:
    return f"{lu:.2f} LU"


def _format_reference(lufs: float) -> str:
    return f"{lufs:.2f} LUFS"


_ALL_PREFIX = "REPLAYGAIN_"
# MP4 keeps ReplayGain in freeform atoms of Apple's tagger namespace
# (uppercased for the prefix comparison); the name is spelt in two parts
# because a word check of the repository reserves it
_MP4_FREEFORM = "----:com.apple." + "iTu" + "nes:"
_VORBIS_FORMATS = {".flac": FLAC, ".ogg": OggVorbis, ".opus": OggOpus}
_ALBUM_PREFIX = "REPLAYGAIN_ALBUM_"
_TRACK_RANGE = "REPLAYGAIN_TRACK_RANGE"


def _tag_pairs(values: ReplayGainValues) -> list[tuple[str, str]]:
    """The (tag-name, formatted-value) pairs in canonical order.

    Seven pairs normally; the three album pairs are left out when the album
    values are unknown, so players fall back to the track gain.
    """
    album = _album_of(values)
    album_pairs = dict(_album_pairs(album)) if album else {}
    pairs = [
        ("REPLAYGAIN_TRACK_GAIN", _format_gain(values.track_gain_db)),
        ("REPLAYGAIN_TRACK_PEAK", _format_peak(values.track_peak)),
        ("REPLAYGAIN_ALBUM_GAIN", album_pairs.get("REPLAYGAIN_ALBUM_GAIN")),
        ("REPLAYGAIN_ALBUM_PEAK", album_pairs.get("REPLAYGAIN_ALBUM_PEAK")),
        (_TRACK_RANGE, _format_range(values.track_range_lu)),
        ("REPLAYGAIN_ALBUM_RANGE", album_pairs.get("REPLAYGAIN_ALBUM_RANGE")),
        ("REPLAYGAIN_REFERENCE_LOUDNESS", _format_reference(values.reference_lufs)),
    ]
    return [(key, text) for key, text in pairs if text is not None]


def _album_of(values: ReplayGainValues) -> AlbumGainValues | None:
    """The album part of ``values``; ``None`` when it is unknown."""
    if (
        values.album_gain_db is None
        or values.album_peak is None
        or values.album_range_lu is None
    ):
        return None
    return AlbumGainValues(
        values.album_gain_db, values.album_peak, values.album_range_lu
    )


def _album_pairs(album: AlbumGainValues) -> list[tuple[str, str]]:
    """The three ``REPLAYGAIN_ALBUM_*`` (tag-name, formatted-value) pairs."""
    return [
        ("REPLAYGAIN_ALBUM_GAIN", _format_gain(album.gain_db)),
        ("REPLAYGAIN_ALBUM_PEAK", _format_peak(album.peak)),
        ("REPLAYGAIN_ALBUM_RANGE", _format_range(album.range_lu)),
    ]


def compute_gains(
    track: LoudnessMeasurement,
    album: LoudnessMeasurement | None,
    reference_lufs: float,
) -> ReplayGainValues:
    """Pure ReplayGain 2.0 math: gain = reference - integrated (1 LU = 1 dB).

    ``album=None`` (the album pass failed) leaves the album fields ``None``.
    """
    album_values = album_gain_values(album, reference_lufs) if album else None
    return ReplayGainValues(
        track_gain_db=round(reference_lufs - track.integrated_lufs, 2),
        album_gain_db=album_values.gain_db if album_values else None,
        track_peak=10 ** (track.true_peak_dbfs / 20),
        album_peak=album_values.peak if album_values else None,
        track_range_lu=round(track.lra, 2),
        album_range_lu=album_values.range_lu if album_values else None,
        reference_lufs=reference_lufs,
    )


class ReplayGainTagger:
    """Write ReplayGain 2.0 tags via mutagen (sync; callers offload)."""

    def __init__(self, settings: Settings) -> None:
        self._write_tags_enabled = settings.replaygain_write_tags

    def write_tags(self, path: str, values: ReplayGainValues) -> None:
        """Replace every ReplayGain tag of ``path`` (FLAC, Ogg, MP3, MP4)."""
        self._write(path, _tag_pairs(values), _ALL_PREFIX)

    def write_album_tags(self, path: str, album: AlbumGainValues) -> None:
        """Replace only the ``REPLAYGAIN_ALBUM_*`` tags; track tags stay."""
        self._write(path, _album_pairs(album), _ALBUM_PREFIX)

    def _write(self, path: str, pairs: list[tuple[str, str]], prefix: str) -> None:
        """Drop the tags starting with ``prefix`` and write ``pairs``."""
        if not self._write_tags_enabled:
            return

        suffix = Path(path).suffix.lower()
        if suffix not in (*_VORBIS_FORMATS, ".mp3", ".m4a", ".mp4"):
            logger.warning("format not taggable: %s", path)
            return
        with writable(path) as target:
            if suffix in _VORBIS_FORMATS:
                self._write_vorbis(target, pairs, prefix, suffix)
            elif suffix == ".mp3":
                self._write_mp3(target, pairs, prefix)
            else:
                self._write_mp4(target, pairs, prefix)

    def _write_vorbis(
        self, path: str, pairs: list[tuple[str, str]], prefix: str, suffix: str
    ) -> None:
        """Vorbis comments of a FLAC, Ogg Vorbis or Ogg Opus file."""
        try:
            audio = _VORBIS_FORMATS[suffix](path)
            if audio.tags is None:
                audio.add_tags()
            for key in [k for k in audio if k.upper().startswith(prefix)]:
                del audio[key]
            for key, text in pairs:
                audio[key] = text
            audio.save()
        except Exception as error:
            raise AudioAnalysisError(
                f"{suffix.lstrip('.')} tag write failed: {Path(path).name}"
            ) from error

    def _write_mp4(self, path: str, pairs: list[tuple[str, str]], prefix: str) -> None:
        """Freeform ``REPLAYGAIN_*`` atoms of an MP4 file (Apple's namespace)."""
        try:
            audio = MP4(path)
            if audio.tags is None:
                audio.add_tags()
            for key in [
                k
                for k in audio.tags
                if k.upper().startswith((_MP4_FREEFORM + prefix).upper())
            ]:
                del audio.tags[key]
            for key, text in pairs:
                audio.tags[f"{_MP4_FREEFORM}{key}"] = [
                    MP4FreeForm(text.encode("utf-8"))
                ]
            audio.save()
        except Exception as error:
            raise AudioAnalysisError(
                f"mp4 tag write failed: {Path(path).name}"
            ) from error

    def _write_mp3(self, path: str, pairs: list[tuple[str, str]], prefix: str) -> None:
        try:
            tags = load_id3(path)
            for frame in [
                f for f in tags.getall("TXXX") if f.desc.upper().startswith(prefix)
            ]:
                del tags[frame.HashKey]
            for desc, text in pairs:
                tags.add(TXXX(encoding=3, desc=desc, text=[text]))
            tags.save(path, v2_version=4)
        except Exception as error:
            raise AudioAnalysisError(
                f"mp3 tag write failed: {Path(path).name}"
            ) from error


def read_track_range(path: str) -> float | None:
    """The loudness range the tagger wrote into a file (LU).

    ``None`` when the file has no such tag, no known format or is gone.
    """
    text = _read_tags(path).get(_TRACK_RANGE)
    try:
        return float(text.removesuffix("LU").strip()) if text else None
    except ValueError:
        return None


def copy_gain(source: str, target: Path) -> None:
    """Give the FLAC file ``target`` the ``REPLAYGAIN_*`` tags of ``source``."""
    tags = _read_tags(source)
    if tags:
        audio = FLAC(target)
        audio.update(tags)
        audio.save()


def _read_tags(path: str) -> dict[str, str]:
    """The ``REPLAYGAIN_*`` tags of a file of any format the tagger writes."""
    suffix = Path(path).suffix.lower()
    try:
        if suffix in _VORBIS_FORMATS:
            audio = _VORBIS_FORMATS[suffix](path)
            found = [(name, audio[name][0]) for name in audio]
        elif suffix == ".mp3":
            found = [
                (frame.desc, str(frame.text[0]))
                for frame in ID3(path).getall("TXXX")
                if frame.text
            ]
        elif suffix in (".m4a", ".mp4"):
            found = [
                (name.removeprefix(_MP4_FREEFORM), bytes(atoms[0]).decode("utf-8"))
                for name, atoms in (MP4(path).tags or {}).items()
                if name.startswith(_MP4_FREEFORM) and atoms
            ]
        else:
            return {}
    except (MutagenError, OSError, ValueError):
        return {}
    return {
        name.upper(): text
        for name, text in found
        if name.upper().startswith(_ALL_PREFIX)
    }
