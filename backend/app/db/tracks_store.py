"""Track rows: upserts, lyrics results, counts.

Part of the repository (:mod:`app.db.repository` re-exports every public
name); callers pass in an ``AsyncSession``.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Collection, Mapping
from pathlib import PurePosixPath
from typing import Any

from sqlalchemy import Select, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Track, _utc_now

logger = logging.getLogger(__name__)


def _existing_track_query(request_id: str, data: Mapping[str, Any]) -> Select:
    """Build the lookup for the Track row an upsert entry refers to.

    Precedence: the file path (unique per audio file, so two tracks sharing
    a number on different discs never collide); else ``(disc_number,
    track_number)``; else the title. The disc number only narrows the number
    lookup when the entry carries one.
    """
    stmt = select(Track).where(Track.request_id == request_id)
    file_path = data.get("file_path")
    if file_path is not None:
        return stmt.where(Track.file_path == file_path)
    track_number = data.get("track_number")
    if track_number is None:
        return stmt.where(Track.title == data.get("title"))
    stmt = stmt.where(Track.track_number == track_number)
    disc_number = data.get("disc_number")
    if disc_number is not None:
        stmt = stmt.where(Track.disc_number == disc_number)
    return stmt


def _apply_track_data(track: Track, data: Mapping[str, Any]) -> None:
    """Copy an upsert entry onto ``track``; absent optional fields keep values."""
    track.title = _track_title(track, data)
    track.artist_name = data.get("artist_name", track.artist_name)
    track.album_name = data.get("album_name", track.album_name)
    track.track_number = data.get("track_number", track.track_number)
    if data.get("disc_number") is not None:
        track.disc_number = int(data["disc_number"])
    if data.get("file_path") is not None:
        track.file_path = data["file_path"]
    duration = data.get("duration")
    if duration is not None:
        track.duration = int(duration)
    _apply_file_format(track, data)
    track.updated_at = _utc_now()


_FORMAT_FIELDS = ("isrc", "codec", "bit_depth", "sample_rate", "bitrate_kbps")


def _apply_file_format(track: Track, data: Mapping[str, Any]) -> None:
    """Copy the file's ISRC and format when the entry carries them."""
    for name in _FORMAT_FIELDS:
        if data.get(name) is not None:
            setattr(track, name, data[name])
    if data.get("lossy") is not None:
        track.lossy = bool(data["lossy"])


def _track_title(track: Track, data: Mapping[str, Any]) -> str:
    """The title to store: never empty (``tracks.title`` is NOT NULL).

    A missing or blank incoming title (an import can omit it) keeps the stored
    one; a new row falls back to the file name, then to ``Track {n}``.
    """
    title = data.get("title")
    if isinstance(title, str) and title.strip():
        return title
    if track.title:
        return track.title
    path = data.get("file_path") or track.file_path
    if path:
        return PurePosixPath(str(path).replace("\\", "/")).stem or "Unknown track"
    number = data.get("track_number") or track.track_number
    return f"Track {number}" if number else "Unknown track"


async def get_track_by_number(
    session: AsyncSession, request_id: str, track_number: int
) -> Track | None:
    """Return one track of a request by its human-facing track number.

    The single lookup used by the per-track lyrics preview and retry
    endpoints, so consumers never need an internal ``track_id``. A request
    with duplicate track numbers (multi-disc imports) matches the
    lowest-id track with that number.
    """
    stmt = (
        select(Track)
        .where(Track.request_id == request_id, Track.track_number == track_number)
        .order_by(Track.id.asc())
    )
    return (await session.execute(stmt)).scalars().first()


# finds the row an entry refers to before the core lookup (an extension's ids)
TrackFinder = Callable[[AsyncSession, str, Mapping[str, Any]], Awaitable[Track | None]]


async def upsert_tracks_from_webhook(
    session: AsyncSession,
    request_id: str,
    tracks_data: list[Mapping[str, Any]],
    *,
    find: TrackFinder | None = None,
    commit: bool = True,
) -> list[Track]:
    """Insert or update Track rows for a request from imported track data.

    Each entry is matched to an existing row by ``find`` (when given), then
    by :func:`_existing_track_query` (file path → disc + track number →
    title); unmatched entries become new rows. Entries of one batch never
    overwrite each other as long as they carry distinct file paths. The rows
    come back in the order of ``tracks_data``.
    """
    upserted: list[Track] = []
    for data in tracks_data:
        track = await find(session, request_id, data) if find else None
        if track is None:
            stmt = _existing_track_query(request_id, data)
            track = (await session.execute(stmt)).scalars().first()
        if track is None:
            track = Track(request_id=request_id)
            session.add(track)
        _apply_track_data(track, data)
        upserted.append(track)
    if commit:
        await session.commit()
    return upserted


async def update_track_lyrics_result(
    session: AsyncSession,
    track_id: int,
    status: str,
    kind: str | None = None,
    file_path: str | None = None,
    source_language: str | None = None,
    translated_as: str | None = None,
    edited_at: str | None = None,
) -> Track | None:
    """Persist a track's lyrics outcome: status, kind, and file path in one call.

    ``kind``, ``file_path`` and ``translated_as`` (language and mode of a
    translation) are always written. Pass ``"synced"`` or
    ``"plain"`` plus the written file path when the track produced a lyrics
    file; leave both as ``None`` to clear them (e.g. a ``not_found`` or
    ``instrumental`` outcome).
    ``source_language`` is written only when provided (the detected ISO
    639-1 code) so a ``None`` never erases a previously persisted value.
    ``edited_at`` is the mark of a file that was corrected by hand and taken
    over.
    """
    track = await session.get(Track, track_id)
    if track is None:
        return None
    track.lyrics_status = status
    track.lyrics_kind = kind
    track.lyrics_file_path = file_path
    track.lyrics_edited_at = edited_at
    if source_language is not None:
        track.source_language = source_language
    track.translated_as = translated_as
    track.updated_at = _utc_now()
    await session.commit()
    return track


async def update_track_lyrics_source(
    session: AsyncSession,
    track_id: int,
    lyrics_source: str | None,
    lyrics_provider: str | None = None,
) -> Track | None:
    """Persist where a track's lyrics came from.

    ``lyrics_source``: ``syncedlyrics`` or an extension's source;
    ``lyrics_provider``: who had them there.
    """
    track = await session.get(Track, track_id)
    if track is None:
        return None
    track.lyrics_source = lyrics_source
    track.lyrics_provider = lyrics_provider
    track.updated_at = _utc_now()
    await session.commit()
    return track


async def update_track_source_language(
    session: AsyncSession,
    track_id: int,
    source_language: str | None,
) -> Track | None:
    """Persist the detected source language on a track row.

    Called for every track whose lyrics were fetched, before any
    translation decision; ``None`` clears the value (detection disabled or
    failed).
    """
    track = await session.get(Track, track_id)
    if track is None:
        return None
    track.source_language = source_language
    track.updated_at = _utc_now()
    await session.commit()
    return track


async def track_file_paths_in_use(
    session: AsyncSession, paths: Collection[str]
) -> set[str]:
    """Return the subset of ``paths`` that some track row points at."""
    if not paths:
        return set()
    stmt = select(Track.file_path).where(Track.file_path.in_(list(paths)))
    return {str(path) for path in (await session.execute(stmt)).scalars().all()}


async def list_track_file_paths(session: AsyncSession) -> set[str]:
    """Every file path a track row points at."""
    stmt = select(Track.file_path).where(Track.file_path.is_not(None))
    return {str(path) for path in (await session.execute(stmt)).scalars().all()}


async def set_tracks_wanted(
    session: AsyncSession,
    request_id: str,
    wanted_ids: Collection[int] | None,
) -> None:
    """Write ``tracks.wanted`` for every track of a request and commit.

    ``wanted_ids=None`` marks every track wanted; otherwise exactly the
    listed tracks are wanted and the rest are not.
    """
    stmt = update(Track).where(Track.request_id == request_id)
    if wanted_ids is None:
        stmt = stmt.values(wanted=True)
    else:
        stmt = stmt.values(wanted=Track.id.in_(list(wanted_ids)))
    await session.execute(stmt)
    await session.commit()


async def count_tracks_with_status(
    session: AsyncSession, request_ids: Collection[str], lyrics_status: str
) -> int:
    """Count the tracks of the given requests whose lyrics are in a status."""
    if not request_ids:
        return 0
    stmt = (
        select(func.count())
        .select_from(Track)
        .where(
            Track.request_id.in_(list(request_ids)),
            Track.lyrics_status == lyrics_status,
        )
    )
    return int((await session.execute(stmt)).scalar_one())


async def count_tracks_with_files(session: AsyncSession, request_id: str) -> int:
    """Return how many tracks of a request point at an audio file on disk."""
    stmt = (
        select(func.count())
        .select_from(Track)
        .where(Track.request_id == request_id, Track.file_path.is_not(None))
    )
    return int((await session.execute(stmt)).scalar_one())
