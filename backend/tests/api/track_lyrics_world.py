"""Requests with lyrics files, and a provider and a model that are not real."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, NamedTuple

import httpx
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

import app.db.models  # noqa: F401
from app.core.task_manager import TaskManager
from app.db import repository

TOKEN = "test-token"
HEADERS = {"X-Internal-Token": TOKEN}
USER_ID = 7
OTHER_USER_ID = 8
OWNER_PARAMS = {"telegram_user_id": USER_ID}
OWNER_BODY: dict[str, Any] = {"telegram_user_id": USER_ID}
RETRY_URL = "/api/v1/requests/{request_id}/tracks/{track_number}/retry-lyrics"
DETAIL_URL = "/api/v1/requests/{request_id}"
TMA_DETAIL_URL = "/api/v1/tma/requests/{request_id}"
# Statuses that own a lyrics file on disk after seeding.
FILE_STATUSES = frozenset({"translated", "translated_low_quality", "failed"})


class RecordingProcessor:
    """Stub RequestProcessor capturing lyrics re-run scheduling calls."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Mapping[str, str] | None, bool]] = []
        self.single_track_ids: list[int | None] = []

    async def schedule_retranslate(
        self,
        request_id: str,
        overrides: Mapping[str, str] | None = None,
        is_retranslate: bool = True,
        single_track_id: int | None = None,
    ) -> None:
        self.calls.append(
            (request_id, dict(overrides) if overrides else None, is_retranslate)
        )
        self.single_track_ids.append(single_track_id)


class LyricsEnv(NamedTuple):
    app: FastAPI
    client: httpx.AsyncClient
    factory: async_sessionmaker[AsyncSession]
    processor: RecordingProcessor
    task_manager: TaskManager


class TrackSpec(NamedTuple):
    """One seeded track: its number, lyrics status, kind, language, lines."""

    number: int
    status: str
    kind: str | None = None
    language: str | None = None
    lines: tuple[str, ...] = ()


class Seed(NamedTuple):
    request_id: str
    track_ids: dict[int, int]
    audio_files: dict[int, str]
    lyrics_files: dict[int, str]


def lines(*values: str) -> tuple[str, ...]:
    """Build a tuple of lyrics lines for a seeded track."""
    return values


def not_found(number: int) -> TrackSpec:
    """Shorthand for a seeded track that never produced lyrics."""
    return TrackSpec(number, "not_found")


async def seed_request(
    factory: async_sessionmaker[AsyncSession],
    tmp_path: Any,
    specs: tuple[TrackSpec, ...],
    *,
    request_status: str = "completed",
) -> Seed:
    """Create a request whose tracks carry the given lyrics states.

    Every track gets a real audio file under ``tmp_path``; statuses that own
    lyrics (``translated`` / ``translated_low_quality`` / ``failed``) also get
    a real lyrics file carrying the spec's lines.
    """
    audio_files: dict[int, str] = {}
    lyrics_files: dict[int, str] = {}
    for spec in specs:
        audio = Path(tmp_path) / f"{spec.number:02d} - Track {spec.number}.flac"
        audio.write_bytes(b"fake-audio")
        audio_files[spec.number] = str(audio)

    async with factory() as session:
        row = await repository.create_request(
            session,
            telegram_user_id=USER_ID,
            source_type="text",
            text_query="Radiohead OK Computer",
        )
        request_id = row.id
        tracks = await repository.upsert_tracks_from_webhook(
            session,
            request_id,
            [
                {
                    "title": f"Track {spec.number}",
                    "artist_name": "Radiohead",
                    "album_name": "OK Computer",
                    "track_number": spec.number,
                    "file_path": audio_files[spec.number],
                }
                for spec in specs
            ],
        )
        track_ids: dict[int, int] = {}
        for track, spec in zip(tracks, specs, strict=True):
            track_ids[spec.number] = track.id
            lyrics_path: str | None = None
            if spec.status in FILE_STATUSES and spec.kind is not None:
                suffix = ".lrc" if spec.kind == "synced" else ".txt"
                lyrics_path = str(Path(audio_files[spec.number]).with_suffix(suffix))
                Path(lyrics_path).write_text(
                    "\n".join(spec.lines) + "\n", encoding="utf-8"
                )
                lyrics_files[spec.number] = lyrics_path
            await repository.update_track_lyrics_result(
                session,
                track.id,
                spec.status,
                kind=spec.kind,
                file_path=lyrics_path,
                source_language=spec.language,
            )
        await repository.update_request_status(session, request_id, request_status)
    return Seed(
        request_id=request_id,
        track_ids=track_ids,
        audio_files=audio_files,
        lyrics_files=lyrics_files,
    )


async def request_status(
    factory: async_sessionmaker[AsyncSession], request_id: str
) -> str:
    """Return the request's current status."""
    async with factory() as session:
        row = await repository.get_request(session, request_id)
    assert row is not None
    return row.status
