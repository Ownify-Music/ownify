"""Tests for the Ebur128Analyzer (ffmpeg ebur128 subprocess + stderr parse)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from app.audio.ebur128 import Ebur128Analyzer, LoudnessMeasurement
from app.config import Settings
from app.core.errors import AudioAnalysisError

_CANNED_SUMMARY = (
    "[Parsed_ebur128_0 @ 0x55d1] Summary:\n"
    "\n"
    "  Integrated loudness:\n"
    "    I:         -14.2 LUFS\n"
    "    Threshold: -25.7 LUFS\n"
    "\n"
    "  Loudness range:\n"
    "    LRA:         8.5 LU\n"
    "    Threshold: -38.2 LUFS\n"
    "    LRA low:   -20.1 LUFS\n"
    "    LRA high:  -13.1 LUFS\n"
    "\n"
    "  True peak:\n"
    "    Peak:      -1.2 dBFS\n"
)


def _settings(timeout: int = 300) -> Settings:
    return Settings(ebur128_timeout_seconds=timeout)


class _FakeProc:
    """Mimics asyncio's Process: ``returncode`` stays ``None`` while running."""

    def __init__(self, stderr: bytes, returncode: int, delay: float = 0.0):
        self._stderr = stderr
        self._delay = delay
        self._exit_code = returncode
        self.returncode: int | None = None
        self.killed = False

    async def communicate(self) -> tuple[bytes, bytes]:
        if self._delay:
            await asyncio.sleep(self._delay)
        self.returncode = self._exit_code
        return b"", self._stderr

    def kill(self) -> None:
        self.killed = True
        self.returncode = -9

    async def wait(self) -> int:
        return self.returncode if self.returncode is not None else 0


def _patch_exec(monkeypatch: pytest.MonkeyPatch, proc: _FakeProc) -> list[list[str]]:
    calls: list[list[str]] = []

    async def _fake_exec(*args: str, **kwargs: object) -> _FakeProc:
        calls.append(list(args))
        return proc

    monkeypatch.setattr(
        "app.audio.ffmpeg_runner.asyncio.create_subprocess_exec", _fake_exec
    )
    return calls


@pytest.mark.asyncio
async def test_analyze_track_real_sine_flac(sine_flac: Path) -> None:
    analyzer = Ebur128Analyzer(_settings())
    measurement = await analyzer.analyze_track(str(sine_flac))
    assert isinstance(measurement, LoudnessMeasurement)
    assert -60.0 < measurement.integrated_lufs < 0.0
    assert measurement.true_peak_dbfs <= 0.0
    assert measurement.lra >= 0.0


@pytest.mark.asyncio
async def test_parse_canned_summary_exact_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proc = _FakeProc(_CANNED_SUMMARY.encode(), returncode=0)
    _patch_exec(monkeypatch, proc)
    analyzer = Ebur128Analyzer(_settings())
    measurement = await analyzer.analyze_track("/music/Artist/Album/01 - Song.flac")
    assert measurement.integrated_lufs == pytest.approx(-14.2)
    assert measurement.true_peak_dbfs == pytest.approx(-1.2)
    assert measurement.lra == pytest.approx(8.5)


@pytest.mark.asyncio
async def test_nonzero_exit_code_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    proc = _FakeProc(b"some noise", returncode=1)
    _patch_exec(monkeypatch, proc)
    analyzer = Ebur128Analyzer(_settings())
    with pytest.raises(AudioAnalysisError, match=r"exited with code 1: broken\.flac"):
        await analyzer.analyze_track("/music/broken.flac")


@pytest.mark.asyncio
async def test_garbage_stderr_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    proc = _FakeProc(b"no summary here at all", returncode=0)
    _patch_exec(monkeypatch, proc)
    analyzer = Ebur128Analyzer(_settings())
    with pytest.raises(AudioAnalysisError, match="unparseable.*garbage\\.flac"):
        await analyzer.analyze_track("/music/garbage.flac")


@pytest.mark.asyncio
async def test_timeout_kills_process_and_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proc = _FakeProc(b"", returncode=0, delay=5.0)
    _patch_exec(monkeypatch, proc)
    analyzer = Ebur128Analyzer(_settings(timeout=0))
    with pytest.raises(AudioAnalysisError, match="timeout after 0s.*slow\\.flac"):
        await analyzer.analyze_track("/music/slow.flac")
    assert proc.killed


@pytest.mark.asyncio
async def test_analyze_album_empty_list_raises() -> None:
    analyzer = Ebur128Analyzer(_settings())
    with pytest.raises(AudioAnalysisError, match="no inputs"):
        await analyzer.analyze_album([])


@pytest.mark.asyncio
async def test_analyze_album_argv_three_inputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proc = _FakeProc(_CANNED_SUMMARY.encode(), returncode=0)
    calls = _patch_exec(monkeypatch, proc)
    analyzer = Ebur128Analyzer(_settings())
    paths = ["/m/a/01.flac", "/m/a/02.flac", "/m/a/03.flac"]
    await analyzer.analyze_album(paths)
    argv = calls[0]
    assert argv[:3] == ["ffmpeg", "-nostats", "-hide_banner"]
    assert argv[3:9] == ["-i", paths[0], "-i", paths[1], "-i", paths[2]]
    assert argv[9] == "-filter_complex"
    assert (
        argv[10]
        == "[0:a][1:a][2:a]concat=n=3:v=0:a=1[cat];[cat]ebur128=peak=true:framelog=quiet[out]"
    )
    assert argv[11:13] == ["-map", "[out]"]
    assert argv[-3:] == ["-f", "null", "-"]


@pytest.mark.asyncio
async def test_analyze_album_real_two_track_concat(album_flacs: list[Path]) -> None:
    """The concat program measurement is a valid LoudnessMeasurement whose
    integrated value sits between the two per-track values (sanity of the
    concatenated-program gating)."""
    analyzer = Ebur128Analyzer(_settings())
    track_a = await analyzer.analyze_track(str(album_flacs[0]))
    track_b = await analyzer.analyze_track(str(album_flacs[1]))
    album = await analyzer.analyze_album([str(p) for p in album_flacs])

    assert isinstance(album, LoudnessMeasurement)
    assert -60.0 < album.integrated_lufs < 0.0
    assert album.true_peak_dbfs <= 0.0
    assert album.lra >= 0.0
    low, high = sorted((track_a.integrated_lufs, track_b.integrated_lufs))
    assert low - 1.0 <= album.integrated_lufs <= high + 1.0


@pytest.mark.asyncio
async def test_analyze_album_single_track_delegates_to_track(
    album_flacs: list[Path],
) -> None:
    analyzer = Ebur128Analyzer(_settings())
    as_track = await analyzer.analyze_track(str(album_flacs[0]))
    as_album = await analyzer.analyze_album([str(album_flacs[0])])
    assert as_album == as_track


@pytest.mark.asyncio
async def test_analyze_album_timeout_scales_with_track_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proc = _FakeProc(_CANNED_SUMMARY.encode(), returncode=0)
    _patch_exec(monkeypatch, proc)
    timeouts: list[float] = []
    real_wait_for = asyncio.wait_for

    async def _spy_wait_for(awaitable: object, timeout: float) -> object:
        timeouts.append(timeout)
        return await real_wait_for(awaitable, timeout)  # type: ignore[arg-type]

    monkeypatch.setattr("app.audio.ffmpeg_runner.asyncio.wait_for", _spy_wait_for)
    analyzer = Ebur128Analyzer(_settings(timeout=300))

    await analyzer.analyze_album(["/m/a/01.flac", "/m/a/02.flac", "/m/a/03.flac"])
    await analyzer.analyze_track("/m/a/01.flac")

    assert timeouts == [900, 300]
