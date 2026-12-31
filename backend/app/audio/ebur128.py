"""Ebur128Analyzer — ffmpeg subprocess loudness measurement (EBU R128).

Measures Integrated Loudness (LUFS), Loudness Range (LRA), and True Peak
(dBFS) with ffmpeg's ``ebur128`` filter and parses the ``Summary:`` block
the filter emits on stderr. Read-only analysis: the audio stream is never
touched.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

from app.audio.ffmpeg_runner import run_ffmpeg
from app.config import Settings
from app.core.errors import AudioAnalysisError

logger = logging.getLogger(__name__)

_I_RE = re.compile(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS")
_LRA_RE = re.compile(r"LRA:\s*(\d+(?:\.\d+)?)\s*LU")
_PEAK_RE = re.compile(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS")

# framelog=quiet: no per-frame (100 ms) log lines — about 100 KB of stderr
# per minute of audio, buffered in memory for nothing. The Summary block the
# parser reads is printed regardless.
_EBUR128_FILTER = "ebur128=peak=true:framelog=quiet"


@dataclass
class LoudnessMeasurement:
    """One ebur128 program measurement."""

    integrated_lufs: float
    true_peak_dbfs: float
    lra: float


class Ebur128Analyzer:
    """Run ffmpeg ebur128 passes and parse their stderr summaries."""

    def __init__(self, settings: Settings) -> None:
        self._timeout = settings.ebur128_timeout_seconds

    async def analyze_track(self, path: str) -> LoudnessMeasurement:
        """Measure a single audio file (first audio stream only)."""
        args = [
            "ffmpeg",
            "-nostats",
            "-hide_banner",
            "-i",
            path,
            "-filter_complex",
            f"[0:a:0]{_EBUR128_FILTER}[out]",
            "-map",
            "[out]",
            "-f",
            "null",
            "-",
        ]
        return await self._run_and_parse(args, label=Path(path).name)

    async def analyze_album(self, paths: list[str]) -> LoudnessMeasurement:
        """Measure ALL tracks concatenated into ONE program (BS.1770 gating
        over the full album — not an energy-sum of per-track values).

        The concatenated program decodes every file, so the wall-clock
        timeout is the per-track timeout multiplied by the track count."""
        if not paths:
            raise AudioAnalysisError("no inputs for album analysis")
        if len(paths) == 1:
            return await self.analyze_track(paths[0])

        args = ["ffmpeg", "-nostats", "-hide_banner"]
        for path in paths:
            args += ["-i", path]
        inputs = "".join(f"[{i}:a]" for i in range(len(paths)))
        filter_complex = (
            f"{inputs}concat=n={len(paths)}:v=0:a=1[cat];[cat]{_EBUR128_FILTER}[out]"
        )
        args += ["-filter_complex", filter_complex, "-map", "[out]", "-f", "null", "-"]
        label = Path(paths[0]).parent.name or Path(paths[0]).name or "album"
        return await self._run_and_parse(
            args, label=label, timeout=self._timeout * len(paths)
        )

    async def _run_and_parse(
        self, args: list[str], label: str, timeout: float | None = None
    ) -> LoudnessMeasurement:
        """Run one ffmpeg invocation and parse its stderr summary.

        ``timeout`` defaults to the per-track ``EBUR128_TIMEOUT_SECONDS``.
        """
        text = await run_ffmpeg(
            args,
            timeout=self._timeout if timeout is None else timeout,
            label=label,
            tool="ebur128",
        )
        return self._parse_summary(text, label)

    @staticmethod
    def _parse_summary(stderr_text: str, label: str) -> LoudnessMeasurement:
        """Extract I / LRA / Peak from the ebur128 ``Summary:`` block."""
        if "Summary:" not in stderr_text:
            raise AudioAnalysisError(f"unparseable ebur128 output: {label}")

        summary_text = stderr_text.rsplit("Summary:", 1)[-1]

        integrated = _I_RE.search(summary_text)
        lra = _LRA_RE.search(summary_text)
        peak = _PEAK_RE.search(summary_text)
        if integrated is None or lra is None or peak is None:
            raise AudioAnalysisError(f"unparseable ebur128 output: {label}")

        return LoudnessMeasurement(
            integrated_lufs=float(integrated.group(1)),
            true_peak_dbfs=float(peak.group(1)),
            lra=float(lra.group(1)),
        )
