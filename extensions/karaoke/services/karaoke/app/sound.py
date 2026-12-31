"""Reading and writing sound with ffmpeg, a piece at a time."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any, NamedTuple

import numpy as np

# of the voice model
RATE = 44_100
CHANNELS = 2
# of the word model
SPEECH_RATE = 16_000
_TIMEOUT = 600


class SoundError(Exception):
    """A file cannot be read or written."""


class Sound(NamedTuple):
    """What a file holds."""

    seconds: float
    # more than 16 bits per sample
    deep: bool


def _run(*command: str) -> bytes:
    try:
        return subprocess.run(
            command, check=True, capture_output=True, timeout=_TIMEOUT
        ).stdout
    except (subprocess.SubprocessError, OSError) as error:
        said = getattr(error, "stderr", None) or b""
        raise SoundError(said.decode(errors="replace")[-300:] or str(error)) from None


def probe(path: Path) -> Sound:
    """The length of a file and how fine its samples are."""
    answer = json.loads(
        _run(
            "ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=bits_per_raw_sample:format=duration",
            "-of", "json", str(path),
        )
    )  # fmt: skip
    try:
        seconds = float(answer["format"]["duration"])
        bits = int(answer["streams"][0].get("bits_per_raw_sample") or 16)
    except (KeyError, IndexError, ValueError):
        raise SoundError("no sound in it") from None
    return Sound(seconds, bits > 16)


def pieces(path: Path, length: int) -> Iterator[np.ndarray]:
    """The samples as arrays of (channels, up to ``length``), 44.1 kHz stereo."""
    with _process(
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
        "-ac", str(CHANNELS), "-ar", str(RATE), "-f", "f32le", "-",
        stdout=subprocess.PIPE,
    ) as process:  # fmt: skip
        size = length * CHANNELS * 4
        while data := process.stdout.read(size):
            whole = len(data) - len(data) % (CHANNELS * 4)
            if whole:
                yield np.frombuffer(data[:whole], np.float32).reshape(-1, CHANNELS).T


@contextmanager
def flac_writer(path: Path, *, deep: bool) -> Iterator[IO[bytes]]:
    """Where to write samples of 44.1 kHz stereo to get a FLAC file."""
    depth = (
        ["-sample_fmt", "s32", "-bits_per_raw_sample", "24"]
        if deep
        else ["-sample_fmt", "s16"]
    )
    with _process(
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-f", "f32le", "-ac", str(CHANNELS), "-ar", str(RATE), "-i", "-",
        "-c:a", "flac", *depth, str(path),
        stdin=subprocess.PIPE,
    ) as process:  # fmt: skip
        yield process.stdin


@contextmanager
def _process(*command: str, **pipes: Any) -> Iterator[Any]:
    process = subprocess.Popen(command, stderr=subprocess.PIPE, **pipes)
    try:
        yield process
        if process.stdin:
            process.stdin.close()
            process.stdin = None
        _, said = process.communicate(timeout=_TIMEOUT)
        if process.returncode:
            raise SoundError(said.decode(errors="replace")[-300:])
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SoundError(str(error)) from None
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def bytes_of(samples: np.ndarray) -> bytes:
    """Samples of (channels, n) as ffmpeg reads them."""
    return samples.T.astype(np.float32).tobytes()


def speech_of(raw: Path) -> np.ndarray:
    """One-channel samples of 44.1 kHz in a raw file, as 16 kHz."""
    data = _run(
        "ffmpeg", "-nostdin", "-v", "error",
        "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-i", str(raw),
        "-ar", str(SPEECH_RATE), "-f", "f32le", "-",
    )  # fmt: skip
    return np.frombuffer(data, np.float32)
