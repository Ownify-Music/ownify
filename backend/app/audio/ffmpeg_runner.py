"""Run one ffmpeg analysis subprocess with a guaranteed cleanup.

Shared by the loudness analyzer (``ebur128.py``) and the edge-silence
analyzer (``gapless.py``). The subprocess discipline is the same for both:
an argument list (never ``shell=True``), stdout discarded, stderr captured,
a wall-clock timeout, and :class:`~app.core.errors.AudioAnalysisError` on
any failure.

The process never outlives the awaiting coroutine: on a timeout, on task
cancellation (request cancel, ``cancel_and_wait``, shutdown) and on any
other exception a still-running ffmpeg is killed and reaped before the
error propagates — ``CancelledError`` is re-raised unchanged.
"""

from __future__ import annotations

import asyncio
import logging

from app.core.errors import AudioAnalysisError

logger = logging.getLogger(__name__)


async def run_ffmpeg(args: list[str], *, timeout: float, label: str, tool: str) -> str:
    """Run ffmpeg with ``args`` and return its decoded stderr.

    Args:
        args: Full argument list, starting with ``"ffmpeg"``.
        timeout: Wall-clock budget in seconds.
        label: Short file/album name for error messages.
        tool: Filter name for error messages (``ebur128``, ``silencedetect``).

    Raises:
        AudioAnalysisError: ffmpeg missing, timeout, or non-zero exit code.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as error:
        logger.error("ffmpeg not available — %s analysis impossible", tool)
        raise AudioAnalysisError("ffmpeg not available") from error

    try:
        _, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except TimeoutError as error:
        await _kill(proc)
        raise AudioAnalysisError(f"{tool} timeout after {timeout}s: {label}") from error
    except BaseException:
        await _kill(proc)
        raise

    if proc.returncode != 0:
        raise AudioAnalysisError(f"ffmpeg exited with code {proc.returncode}: {label}")
    return stderr.decode("utf-8", errors="replace")


async def _kill(proc: asyncio.subprocess.Process) -> None:
    """Kill a still-running process and reap it; no-op once it exited."""
    if proc.returncode is not None:
        return
    try:
        proc.kill()
    except ProcessLookupError:
        return
    await proc.wait()
