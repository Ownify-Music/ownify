"""Music for the tests: tones with tags, written into the shared data."""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, HTTPException

router = APIRouter()

SECONDS = 14


async def write_tone(
    path: Path,
    tags: dict[str, Any],
    *,
    seconds: float = SECONDS,
    note: int = 1,
) -> None:
    """A tone of its own for every ``note``; the format follows the name."""
    path.parent.mkdir(parents=True, exist_ok=True)
    source = f"sine=frequency={220 + 55 * note}:sample_rate=44100:duration={seconds}"
    named = [f"-metadata={key}={value}" for key, value in tags.items()]
    pairs = [part for item in named for part in item.split("=", 1)]
    process = await asyncio.create_subprocess_exec(
        *("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", source, "-ac", "2"),
        *pairs,
        str(path),
        stderr=asyncio.subprocess.PIPE,
    )
    _, problem = await process.communicate()
    if process.returncode:
        raise HTTPException(500, problem.decode())


def tags_of(artist: str, album: str, title: str, number: int) -> dict[str, Any]:
    return {
        "artist": artist,
        "album_artist": album and artist,
        "album": album,
        "title": title,
        "track": number,
    }


@router.post("/album")
async def write_album(
    folder: str = Body(),
    artist: str = Body(),
    album: str = Body(),
    titles: list[str] = Body(),
    suffix: str = Body("flac"),
) -> list[str]:
    """An album under ``/data``; answers with its paths."""
    paths = []
    for number, title in enumerate(titles, 1):
        path = Path("/data") / folder / f"{number:02d} - {title}.{suffix}"
        await write_tone(path, tags_of(artist, album, title, number), note=number)
        paths.append(str(path))
    return paths


@router.get("/files")
async def files(folder: str) -> list[str]:
    """Every file under a folder of ``/data``, relative to it."""
    root = Path("/data") / folder
    return sorted(
        path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
    )


@router.get("/tags")
async def tags(path: str) -> dict[str, list[str]]:
    """The tags of a file, names in lower case."""
    from mutagen import File

    found = File(Path("/data") / path)
    if found is None:
        raise HTTPException(404)
    return {
        key.lower(): [
            str(item) for item in (value if isinstance(value, list) else [value])
        ]
        for key, value in dict(found.tags or {}).items()
    }


@router.get("/text")
async def text(path: str) -> str:
    return (Path("/data") / path).read_text(encoding="utf-8")


@router.delete("")
async def remove(folder: str) -> None:
    shutil.rmtree(Path("/data") / folder)
