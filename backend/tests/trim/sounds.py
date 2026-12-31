"""Audio files with silence at their ends."""

from __future__ import annotations

import subprocess
from pathlib import Path

CODECS = {
    ".flac": ["-c:a", "flac"],
    ".mp3": ["-c:a", "libmp3lame", "-b:a", "64k"],
    ".m4a": ["-c:a", "aac", "-b:a", "64k"],
    ".opus": ["-c:a", "libopus", "-b:a", "48k"],
    ".ogg": ["-c:a", "libvorbis"],
}


def ffmpeg(*args: str) -> bytes:
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", *args],
        check=True,
        capture_output=True,
    ).stdout


def make(
    path: Path,
    *,
    before: float = 0,
    sound: float = 8,
    after: float = 0,
    codec: list[str] | None = None,
) -> Path:
    """Silence, a sweeping tone, silence; lengths in seconds."""
    path.parent.mkdir(parents=True, exist_ok=True)
    whole = before + sound + after
    ffmpeg(
        "-f", "lavfi", "-i",
        f"aevalsrc='between(t,{before},{before + sound})*0.4*sin(2000*t+40*t*t)'"
        f":s=44100:d={whole}",
        "-map_metadata", "-1", *(codec or CODECS[path.suffix]), str(path),
    )  # fmt: skip
    return path


def samples(path: Path) -> bytes:
    """The decoded samples, 32 bits each."""
    return ffmpeg("-i", str(path), "-map", "0:a:0", "-f", "s32le", "-")
