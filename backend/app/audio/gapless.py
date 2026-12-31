"""Gapless analysis — read-only.

Three read-only inspectors over audio files, none of which ever modify a
sample: a pure-Python parser for the LAME tag (encoder delay/padding
embedded in the first MP3 frame's Xing/``Info`` header), a FLAC
STREAMINFO sample-count integrity check via mutagen, and ffmpeg
``silencedetect`` edge-silence measurement plus the pure
continuous-album classifier. The metadata inspectors are defensive: any
structural surprise returns ``None`` — a weird file is data, not an
error. The ffmpeg-based analyzer raises ``AudioAnalysisError`` (the
service treats edge measurement as best-effort).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import mutagen
from mutagen.flac import FLAC

from app.audio.ffmpeg_runner import run_ffmpeg
from app.config import Settings

logger = logging.getLogger(__name__)

_HEAD_BYTES = 4096
_FRAME_MARKERS = (b"Xing", b"Info")
_ENCODER_MARKERS = (b"LAME", b"Lavf")
_ENCODER_MAX_LEN = 20

_SILENCE_EVENT_RE = re.compile(r"silence_(start|end):\s*(-?\d+(?:\.\d+)?)")
# Tolerances for "starts at ~0" and "runs to the window end" checks.
_NEAR_ZERO_S = 0.05
_DECODED_RE = re.compile(r"\btime=(\d+):(\d\d):(\d\d(?:\.\d+)?)")


@dataclass
class LameGaplessInfo:
    """Encoder delay/padding read from a MP3 LAME tag."""

    enc_delay: int
    enc_padding: int
    encoder: str
    gapless_capable: bool


@dataclass
class FlacStreamCheck:
    """FLAC STREAMINFO sample-count integrity result."""

    total_samples: int
    sample_rate: int
    length_seconds: float
    sample_count_consistent: bool


@dataclass
class EdgeSilence:
    """Boundary silence of one track, in milliseconds."""

    leading_ms: int
    trailing_ms: int


def _syncsafe_size(header: bytes) -> int:
    """Decode the syncsafe 28-bit ID3v2 tag size (header bytes 6-9)."""
    return (
        ((header[6] & 0x7F) << 21)
        | ((header[7] & 0x7F) << 14)
        | ((header[8] & 0x7F) << 7)
        | (header[9] & 0x7F)
    )


def _find_earliest(
    data: bytes, needles: tuple[bytes, ...], start: int = 0
) -> int | None:
    positions = [pos for pos in (data.find(n, start) for n in needles) if pos != -1]
    return min(positions) if positions else None


def _read_encoder_string(window: bytes, offset: int) -> str:
    chars: list[str] = []
    for byte in window[offset : offset + _ENCODER_MAX_LEN]:
        if not 0x20 <= byte < 0x7F:
            break
        chars.append(chr(byte))
    return "".join(chars)


def parse_lame_tag(path: str) -> LameGaplessInfo | None:
    """Parse the LAME tag of an MP3 file; ``None`` when impossible.

    Sync callers offload via ``asyncio.to_thread``. Never raises.
    """
    try:
        with open(path, "rb") as handle:
            head = handle.read(_HEAD_BYTES)
    except OSError:
        return None

    offset = 0
    if head[:3] == b"ID3":
        if len(head) < 10:
            return None
        offset = 10 + _syncsafe_size(head)
        if offset >= len(head):
            return None

    window = head[offset:]
    marker_pos = _find_earliest(window, _FRAME_MARKERS)
    if marker_pos is None:
        return None

    encoder_pos = _find_earliest(window, _ENCODER_MARKERS, start=marker_pos + 4)
    if encoder_pos is None:
        return None

    triple_start = encoder_pos + 21
    if triple_start + 3 > len(window):
        return None
    b0, b1, b2 = window[triple_start : triple_start + 3]
    enc_delay = (b0 << 4) | (b1 >> 4)
    enc_padding = ((b1 & 0x0F) << 8) | b2
    return LameGaplessInfo(
        enc_delay=enc_delay,
        enc_padding=enc_padding,
        encoder=_read_encoder_string(window, encoder_pos),
        gapless_capable=enc_delay > 0 or enc_padding > 0,
    )


def validate_flac_samples(path: str) -> FlacStreamCheck | None:
    """Validate FLAC STREAMINFO sample-count integrity; ``None`` when the
    file is not readable as FLAC. Sync callers offload via
    ``asyncio.to_thread``. Never raises.
    """
    try:
        info = FLAC(path).info
    except Exception:
        logger.debug("not readable as FLAC: %s", path)
        return None
    total_samples = info.total_samples
    sample_rate = info.sample_rate
    length_seconds = info.length
    return FlacStreamCheck(
        total_samples=total_samples,
        sample_rate=sample_rate,
        length_seconds=length_seconds,
        sample_count_consistent=abs(length_seconds * sample_rate - total_samples) < 1.0,
    )


def _parse_silences(stderr_text: str) -> list[tuple[float, float | None]]:
    """Walk silencedetect events in order into (start, end|None) pairs.

    A trailing ``None`` end means the silence ran to the end of the
    analyzed window (no matching ``silence_end`` was emitted).
    """
    silences: list[tuple[float, float | None]] = []
    current: float | None = None
    for match in _SILENCE_EVENT_RE.finditer(stderr_text):
        kind, value = match.group(1), float(match.group(2))
        if kind == "start":
            if current is not None:
                silences.append((current, None))
            current = value
        elif current is not None:
            silences.append((current, value))
            current = None
    if current is not None:
        silences.append((current, None))
    return silences


def _leading_ms(stderr_text: str, window_seconds: float) -> int:
    """Leading silence: the first silence starting at ~0, in ms."""
    silences = _parse_silences(stderr_text)
    if not silences or silences[0][0] > _NEAR_ZERO_S:
        return 0
    end = silences[0][1]
    leading = end if end is not None else window_seconds
    return max(0, round(leading * 1000))


def _trailing_ms(
    stderr_text: str, duration_seconds: float, window_seconds: float
) -> int:
    """Trailing silence: the LAST silence running to the window end, in ms."""
    silences = _parse_silences(stderr_text)
    if not silences:
        return 0
    window_end = min(window_seconds, duration_seconds)
    start, end = silences[-1]
    if end is not None and end < window_end - _NEAR_ZERO_S:
        return 0
    return max(0, round((window_end - start) * 1000))


def _decoded_seconds(stderr_text: str) -> float | None:
    """How much ffmpeg decoded, from the last line of its report."""
    found = _DECODED_RE.findall(stderr_text)
    if not found:
        return None
    hours, minutes, seconds = found[-1]
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def classify_continuous_album(
    edges: list[EdgeSilence],
    min_silence_ms: int,
    ratio: float,
) -> int | None:
    """Classify an album as continuous (1) or not (0); ``None`` when the
    album has fewer than two tracks (single-track requests are not
    classifiable).

    A boundary (trailing silence of track N + leading silence of track
    N+1) is seamless when BOTH values are below ``min_silence_ms``.
    """
    if len(edges) < 2:
        return None
    boundaries = len(edges) - 1
    seamless = sum(
        1
        for current, nxt in zip(edges, edges[1:], strict=False)
        if current.trailing_ms < min_silence_ms and nxt.leading_ms < min_silence_ms
    )
    return 1 if seamless / boundaries >= ratio else 0


def read_exact_length(path: str) -> float | None:
    """The length of an audio file in seconds, from its header (blocking)."""
    try:
        audio = mutagen.File(path)
        length = float(getattr(getattr(audio, "info", None), "length", 0) or 0)
    except Exception:  # noqa: BLE001 - a file mutagen cannot read has none
        return None
    return length if length > 0 else None


class GaplessAnalyzer:
    """Measure head/tail silence per track with ffmpeg silencedetect.

    Only the EDGES are decoded (two short ffmpeg runs per track) — cheap
    and read-only. The same subprocess discipline as the loudness
    analyzer applies: argument lists (never ``shell=True``), a wall-clock
    timeout, and ``AudioAnalysisError`` on any failure.
    """

    def __init__(self, settings: Settings) -> None:
        self._noise_floor_db = settings.gapless_noise_floor_db
        self._min_silence_s = settings.gapless_min_silence_s
        self._edge_seconds = settings.gapless_edge_seconds
        self._timeout = settings.ebur128_timeout_seconds

    async def measure_edge_silence(
        self, path: str, duration_seconds: float
    ) -> EdgeSilence:
        """Measure leading and trailing silence of one track in ms."""
        label = Path(path).name
        head_stderr = await self._run_silencedetect(self._head_args(path), label)
        leading = _leading_ms(head_stderr, self._edge_seconds)
        tail_stderr = await self._run_silencedetect(
            self._tail_args(path, duration_seconds), label
        )
        trailing = _trailing_ms(tail_stderr, duration_seconds, self._edge_seconds)
        if self.fills_window(leading) or self.fills_window(trailing):
            return await self.measure_whole(path, duration_seconds)
        return EdgeSilence(leading_ms=leading, trailing_ms=trailing)

    def fills_window(self, silence_ms: int) -> bool:
        """Whether a silence may be longer than what was looked at."""
        return silence_ms >= round((self._edge_seconds - _NEAR_ZERO_S) * 1000)

    async def measure_whole(self, path: str, duration_seconds: float) -> EdgeSilence:
        """Measure the silence at both ends with the whole track decoded.

        A silent track is one silence, told as that of both ends.
        """
        stderr = await self._run_silencedetect(
            ["ffmpeg", "-nostats", "-hide_banner", "-i", path, *self._filter_args()],
            Path(path).name,
        )
        # the length somebody knew may be rounded or estimated
        length = _decoded_seconds(stderr) or duration_seconds
        return EdgeSilence(
            leading_ms=_leading_ms(stderr, length),
            trailing_ms=_trailing_ms(stderr, length, length),
        )

    def _filter_args(self) -> list[str]:
        return [
            "-af",
            f"silencedetect=noise={self._noise_floor_db}dB:d={self._min_silence_s}",
            "-f",
            "null",
            "-",
        ]

    def _head_args(self, path: str) -> list[str]:
        return [
            "ffmpeg",
            "-nostats",
            "-hide_banner",
            "-t",
            str(self._edge_seconds),
            "-i",
            path,
            *self._filter_args(),
        ]

    def _tail_args(self, path: str, duration_seconds: float) -> list[str]:
        seek = max(0.0, duration_seconds - self._edge_seconds)
        return [
            "ffmpeg",
            "-nostats",
            "-hide_banner",
            "-ss",
            str(seek),
            "-i",
            path,
            *self._filter_args(),
        ]

    async def _run_silencedetect(self, args: list[str], label: str) -> str:
        """Run one ffmpeg invocation and return its decoded stderr."""
        return await run_ffmpeg(
            args, timeout=self._timeout, label=label, tool="silencedetect"
        )
