"""Audio formats and quality labels.

Every imported file carries the :class:`AudioFormat` read from the file
itself (``mutagen`` stream info), never a provider's claim. A request's
quality label is the lowest format among its files — ``FLAC 24/96``,
``FLAC 16/44.1``, ``ALAC 24/48``, ``AAC 256``, ``Opus 160``, ``MP3 320`` —
and a request is lossy as soon as one of its files is.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import mutagen

logger = logging.getLogger(__name__)

# The label stored in ``requests.audio_quality`` (e.g. "FLAC 16/44.1").
AudioQuality = str

_LOSSLESS_CODECS = frozenset({"flac", "alac", "wav", "aiff", "wavpack", "ape"})
_CODEC_LABELS = {
    "flac": "FLAC",
    "alac": "ALAC",
    "wav": "WAV",
    "aiff": "AIFF",
    "wavpack": "WavPack",
    "ape": "APE",
    "aac": "AAC",
    "opus": "Opus",
    "vorbis": "Vorbis",
    "mp3": "MP3",
}


@dataclass(frozen=True)
class AudioFormat:
    """The format of one audio file."""

    codec: str
    lossless: bool
    bit_depth: int | None = None
    sample_rate: int | None = None
    bitrate_kbps: int | None = None

    def rank(self) -> tuple[int, int, int, int]:
        """Sort key: lossy below lossless, then depth, rate and bitrate."""
        return (
            int(self.lossless),
            self.bit_depth or 0,
            self.sample_rate or 0,
            self.bitrate_kbps or 0,
        )

    def label(self) -> AudioQuality:
        """``FLAC 24/96`` for lossless, ``AAC 256`` for lossy files."""
        name = _CODEC_LABELS.get(self.codec, self.codec.upper())
        if self.lossless:
            if self.bit_depth and self.sample_rate:
                return f"{name} {self.bit_depth}/{_khz(self.sample_rate)}"
            return name
        if self.bitrate_kbps:
            return f"{name} {self.bitrate_kbps}"
        return name


def _khz(sample_rate: int) -> str:
    return f"{sample_rate / 1000:g}"


def lowest_format(formats: Iterable[AudioFormat | None]) -> AudioFormat | None:
    """The worst of the known formats; ``None`` when none is known."""
    known = [f for f in formats if f is not None]
    return min(known, key=AudioFormat.rank) if known else None


def audio_quality(formats: Iterable[AudioFormat | None]) -> AudioQuality | None:
    """The quality label of a set of files (their lowest format)."""
    lowest = lowest_format(formats)
    return lowest.label() if lowest is not None else None


def any_lossy(formats: Iterable[AudioFormat | None]) -> bool:
    """Whether one of the known formats is lossy."""
    return any(f is not None and not f.lossless for f in formats)


def format_fields(audio_format: AudioFormat | None) -> dict[str, Any]:
    """Track-row fields of an imported file's ``AudioFormat`` (empty if unknown)."""
    if audio_format is None:
        return {}
    return {
        "codec": audio_format.codec,
        "bit_depth": audio_format.bit_depth,
        "sample_rate": audio_format.sample_rate,
        "bitrate_kbps": audio_format.bitrate_kbps,
        "lossy": not audio_format.lossless,
    }


# ─── Reading a file's format ──────────────────────────────────────────────────


def _codec_of(audio: object) -> str | None:
    """The codec of a ``mutagen`` file object, by its type and stream info."""
    kind = type(audio).__name__.lower()
    info = getattr(audio, "info", None)
    if kind == "mp4":
        codec = str(getattr(info, "codec", "") or "").lower()
        if codec.startswith("alac"):
            return "alac"
        if codec.startswith("flac") or codec == "fla":
            return "flac"
        return "aac"
    simple = {
        "flac": "flac",
        "mp3": "mp3",
        "oggopus": "opus",
        "oggvorbis": "vorbis",
        "oggflac": "flac",
        "wave": "wav",
        "aiff": "aiff",
        "wavpack": "wavpack",
        "monkeysaudio": "ape",
    }
    return simple.get(kind)


def _positive(value: object) -> int | None:
    try:
        number = int(value)  # type: ignore[call-overload]
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def read_audio_format(path: str) -> AudioFormat | None:
    """Read the format of ``path`` with mutagen; ``None`` when unreadable.

    Blocking — call it on a worker thread.
    """
    try:
        audio = mutagen.File(path)
    except Exception as error:  # noqa: BLE001 - corrupt or unsupported files
        logger.warning("could not read the audio format of %s: %s", path, error)
        return None
    codec = _codec_of(audio) if audio is not None else None
    if codec is None:
        return None
    info = audio.info
    lossless = codec in _LOSSLESS_CODECS
    bitrate = _positive(getattr(info, "bitrate", None))
    return AudioFormat(
        codec=codec,
        lossless=lossless,
        bit_depth=_positive(getattr(info, "bits_per_sample", None))
        if lossless
        else None,
        # Opus always decodes at 48 kHz; mutagen reports no rate for it
        sample_rate=_positive(getattr(info, "sample_rate", None))
        or (48000 if codec == "opus" else None),
        bitrate_kbps=round(bitrate / 1000) if bitrate else None,
    )
