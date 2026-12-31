"""What the page of a cut shows and plays: peaks of a track, a small MP3."""

from __future__ import annotations

import asyncio
import tempfile
from array import array
from dataclasses import dataclass
from pathlib import Path

from app.audio.ffmpeg_runner import run_ffmpeg
from app.trim.cutter import decode_mono

PEAKS = 600
_FULL_SCALE = 32768


@dataclass(frozen=True)
class Waveform:
    """The length of a track and its loudest sample in each of its parts."""

    duration_ms: int
    # 0–100
    peaks: list[int]


async def read_waveform(path: Path, timeout: float) -> Waveform:
    """Decode a track and measure it.

    Raises:
        AudioAnalysisError: ffmpeg cannot read it.
    """
    with tempfile.TemporaryDirectory(prefix="ownify-wave-") as folder:
        samples = Path(folder) / "mono.pcm"
        duration = await decode_mono(path, samples, timeout)
        return Waveform(duration, await asyncio.to_thread(_peaks, samples))


def _peaks(path: Path) -> list[int]:
    peaks: list[int] = []
    length = path.stat().st_size // 2
    count = min(PEAKS, length)
    # one part at a time: a long recording is large when decoded
    with path.open("rb") as file:
        for index in range(count):
            size = (index + 1) * length // count - index * length // count
            part = array("h", file.read(size * 2))
            peaks.append(round(max(max(part), -min(part)) * 100 / _FULL_SCALE))
    return peaks


async def write_listening_copy(path: Path, target: Path, timeout: float) -> None:
    """A mono MP3 a phone gets quickly; only to hear where to cut."""
    await run_ffmpeg(
        [
            "ffmpeg", "-nostdin", "-nostats", "-hide_banner", "-y", "-i", str(path),
            "-map", "0:a:0", "-map_metadata", "-1", "-ac", "1", "-ar", "44100",
            "-c:a", "libmp3lame", "-b:a", "64k", str(target),
        ],
        timeout=timeout,
        label=path.name,
        tool="listening copy",
    )  # fmt: skip
