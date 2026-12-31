"""Small real audio files for the tests of the inbox."""

from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

import mutagen

_CODECS = {
    ".flac": ["-c:a", "flac"],
    ".mp3": ["-c:a", "libmp3lame", "-b:a", "64k"],
    ".m4a": ["-c:a", "aac", "-b:a", "64k"],
    ".opus": ["-c:a", "libopus", "-b:a", "32k"],
    ".ogg": ["-c:a", "libvorbis"],
}


@lru_cache(maxsize=64)
def _sound(suffix: str, tone: int, seconds: float) -> bytes:
    formats = {".m4a": "ipod"}
    made = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
         f"sine=frequency={tone}:duration={seconds}:sample_rate=48000",
         *_CODECS[suffix], "-map_metadata", "-1", "-movflags", "frag_keyframe+empty_moov",
         "-f", formats.get(suffix, suffix[1:]), "-"],
        check=True, capture_output=True,
    )  # fmt: skip
    return made.stdout


def make(path: Path, *, tone: int = 440, seconds: float = 0.3, **tags: str) -> Path:
    """An audio file with exactly the given easy tags."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_sound(path.suffix, tone, seconds))
    if tags:
        audio = mutagen.File(path, easy=True)
        if audio.tags is None:
            audio.add_tags()
        for key, value in tags.items():
            audio[key] = value
        audio.save()
    return path
