"""Tests for the shared ffmpeg runner: errors, timeout and cancellation cleanup."""

from __future__ import annotations

import asyncio
import sys

import pytest

from app.audio.ffmpeg_runner import run_ffmpeg
from app.core.errors import AudioAnalysisError


class _FakeProc:
    """Mimics asyncio's Process: ``returncode`` stays ``None`` while running."""

    def __init__(self, stderr: bytes = b"", returncode: int = 0, delay: float = 0):
        self._stderr = stderr
        self._delay = delay
        self._exit_code = returncode
        self.returncode: int | None = None
        self.killed = False
        self.waited = False

    async def communicate(self) -> tuple[bytes, bytes]:
        if self._delay:
            await asyncio.sleep(self._delay)
        self.returncode = self._exit_code
        return b"", self._stderr

    def kill(self) -> None:
        self.killed = True
        self.returncode = -9

    async def wait(self) -> int:
        self.waited = True
        return self.returncode if self.returncode is not None else 0


def _patch_exec(monkeypatch: pytest.MonkeyPatch, proc: _FakeProc) -> None:
    async def _fake_exec(*args: str, **kwargs: object) -> _FakeProc:
        return proc

    monkeypatch.setattr(
        "app.audio.ffmpeg_runner.asyncio.create_subprocess_exec", _fake_exec
    )


async def _run(timeout: float = 30) -> str:
    return await run_ffmpeg(
        ["ffmpeg", "-i", "x.flac"], timeout=timeout, label="x.flac", tool="ebur128"
    )


@pytest.mark.asyncio
async def test_returns_decoded_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_exec(monkeypatch, _FakeProc("Summary: ok ✓".encode()))
    assert await _run() == "Summary: ok ✓"


@pytest.mark.asyncio
async def test_non_zero_exit_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_exec(monkeypatch, _FakeProc(b"err", returncode=1))
    with pytest.raises(AudioAnalysisError, match="exited with code 1: x.flac"):
        await _run()


@pytest.mark.asyncio
async def test_missing_ffmpeg_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _missing(*args: str, **kwargs: object) -> _FakeProc:
        raise FileNotFoundError("ffmpeg")

    monkeypatch.setattr(
        "app.audio.ffmpeg_runner.asyncio.create_subprocess_exec", _missing
    )
    with pytest.raises(AudioAnalysisError, match="ffmpeg not available"):
        await _run()


@pytest.mark.asyncio
async def test_timeout_kills_and_reaps(monkeypatch: pytest.MonkeyPatch) -> None:
    proc = _FakeProc(delay=5)
    _patch_exec(monkeypatch, proc)
    with pytest.raises(AudioAnalysisError, match="ebur128 timeout after 0s: x.flac"):
        await _run(timeout=0)
    assert proc.killed
    assert proc.waited


@pytest.mark.asyncio
async def test_cancellation_kills_and_reaps(monkeypatch: pytest.MonkeyPatch) -> None:
    proc = _FakeProc(delay=5)
    _patch_exec(monkeypatch, proc)
    task = asyncio.create_task(_run())
    await asyncio.sleep(0.05)

    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert proc.killed
    assert proc.waited


@pytest.mark.asyncio
async def test_finished_process_is_not_killed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proc = _FakeProc(b"done")
    _patch_exec(monkeypatch, proc)
    await _run()
    assert not proc.killed


@pytest.mark.asyncio
async def test_cancellation_kills_a_real_subprocess() -> None:
    """End to end with a real child process: cancel leaves nothing running."""
    started: list[asyncio.subprocess.Process] = []
    real_exec = asyncio.create_subprocess_exec

    async def _spy_exec(*args: str, **kwargs: object) -> asyncio.subprocess.Process:
        proc = await real_exec(*args, **kwargs)  # type: ignore[arg-type]
        started.append(proc)
        return proc

    sleeper = [sys.executable, "-c", "import time; time.sleep(30)"]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            "app.audio.ffmpeg_runner.asyncio.create_subprocess_exec", _spy_exec
        )
        task = asyncio.create_task(
            run_ffmpeg(sleeper, timeout=60, label="sleep", tool="ebur128")
        )
        while not started:
            await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    assert started[0].returncode is not None
