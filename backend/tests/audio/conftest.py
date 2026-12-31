"""Shared fixtures for the audio domain tests."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def _run_ffmpeg(args: list[str]) -> None:
    subprocess.run(
        ["ffmpeg", "-nostats", "-hide_banner", "-loglevel", "error", *args],
        check=True,
        capture_output=True,
    )


def generate_sine_flac(path: Path, frequency: int, duration: float) -> None:
    """Generate a real sine-wave FLAC via ffmpeg (the backend container
    ships ffmpeg, so tests run against real files)."""
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={frequency}:duration={duration}",
            "-c:a",
            "flac",
            "-y",
            str(path),
        ]
    )


def generate_padded_flac(path: Path, frequency: int = 440) -> None:
    """Generate a FLAC shaped `1s silence + 2s sine + 1s silence` — the
    edge-silence measurement fixture."""
    filter_complex = (
        "aevalsrc=0:d=1[s];"
        f"sine=frequency={frequency}:duration=2[t];"
        "aevalsrc=0:d=1[e];"
        "[s][t][e]concat=n=3:v=0:a=1[out]"
    )
    _run_ffmpeg(
        [
            "-filter_complex",
            filter_complex,
            "-map",
            "[out]",
            "-c:a",
            "flac",
            "-y",
            str(path),
        ]
    )


@pytest.fixture()
def sine_flac(tmp_path: Path) -> Path:
    """A real 2-second 440 Hz sine-wave FLAC."""
    path = tmp_path / "sine.flac"
    generate_sine_flac(path, 440, 2.0)
    return path


@pytest.fixture()
def album_flacs(tmp_path: Path) -> list[Path]:
    """Two DIFFERENT sine FLACs (different frequency and duration)."""
    first = tmp_path / "01 - Track.flac"
    second = tmp_path / "02 - Track.flac"
    generate_sine_flac(first, 440, 2.0)
    generate_sine_flac(second, 880, 3.0)
    return [first, second]


@pytest.fixture()
def padded_flac(tmp_path: Path) -> Path:
    """A real FLAC: 1s leading silence + 2s sine + 1s trailing silence."""
    path = tmp_path / "padded.flac"
    generate_padded_flac(path)
    return path
