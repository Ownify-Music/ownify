"""Rows of a track whose file was replaced by a better one.

The path of the replaced file is noted in the same transaction, until the
file itself is gone: a stop in between is then finished at the next start.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.deletion_store import (
    list_requests_by_ids,
    list_tracks_of_files,
    refresh_request_quality,
)
from app.db.models import ServerState, Track, _utc_now

_KEY = "replaced_files"


async def _noted(session: AsyncSession) -> list[str]:
    row = await session.get(ServerState, _KEY)
    return list(row.value or []) if row else []


async def _note(session: AsyncSession, paths: list[str]) -> None:
    await session.merge(ServerState(key=_KEY, value=paths, updated_at=_utc_now()))


async def point_rows_at(
    session: AsyncSession, old: str, new: str, values: dict[str, Any]
) -> set[str]:
    """Give every row of ``old`` the path ``new`` and the format ``values``.

    The rows are due for a new audio analysis; what is known of their lyrics
    stays. The quality of their requests is written anew.

    Returns:
        The ids of those requests; empty when no row has the file any more,
        nothing is written then.
    """
    rows = await list_tracks_of_files(session, [old])
    if not rows:
        return set()
    for row in rows:
        row.file_path = new
        row.audio_analyzed_at = None
        # the new file is the whole song
        row.trim_start_ms = row.trimmed_ms = 0
        row.silence_state = None
        row.updated_at = _utc_now()
        for name, value in values.items():
            setattr(row, name, value)
    await session.flush()
    request_ids = {row.request_id for row in rows}
    for request in await list_requests_by_ids(session, request_ids):
        await refresh_request_quality(session, request)
    if old != new:
        await _note(session, [*(p for p in await _noted(session) if p != old), old])
    await session.commit()
    return request_ids


async def list_replaced_files(session: AsyncSession) -> list[str]:
    """Replaced files that may still be there; never one a row points at."""
    paths = await _noted(session)
    used = set(
        await session.scalars(select(Track.file_path).where(Track.file_path.in_(paths)))
    )
    return [path for path in paths if path not in used]


async def forget_replaced_file(session: AsyncSession, path: str) -> None:
    """The replaced file is gone."""
    await _note(session, [p for p in await _noted(session) if p != path])
    await session.commit()
