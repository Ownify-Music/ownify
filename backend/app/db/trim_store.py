"""Rows of trimmed files, and tracks with long silence.

Part of the repository (:mod:`app.db.repository`); callers pass in an
``AsyncSession``.
"""

from __future__ import annotations

from collections.abc import Collection
from typing import Any, NamedTuple

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.deletion_store import (
    list_requests_by_ids,
    list_tracks_of_files,
    refresh_request_quality,
)
from app.db.models import Request, Track, _utc_now

# what is known of the silence at the ends of a track; NULL: only that it
# fills the part that was looked at, if it does
SILENCE_MEASURED = "measured"
SILENCE_OFFERED = "offered"
SILENCE_KEPT = "kept"


async def record_trim(
    session: AsyncSession,
    path: str,
    *,
    start_ms: int,
    removed_ms: int,
    duration_ms: int,
    values: dict[str, Any],
) -> set[str]:
    """Write into every row of ``path`` that its file was cut.

    ``start_ms`` is what went from the beginning this time, ``removed_ms``
    what went in all. The rows are due for a new audio analysis. Returns the ids of their requests.
    """
    rows = await list_tracks_of_files(session, [path])
    start_before = max((row.trim_start_ms for row in rows), default=0)
    removed_before = max((row.trimmed_ms for row in rows), default=0)
    now = _utc_now()
    for row in rows:
        row.trim_start_ms = start_before + start_ms
        row.trimmed_ms = removed_before + removed_ms
        row.updated_at = now
        row.silence_state = None
        row.duration = round(duration_ms / 1000)
        row.audio_analyzed_at = None
        row.leading_silence_ms = row.trailing_silence_ms = None
        for name, value in values.items():
            setattr(row, name, value)
    await session.flush()
    request_ids = {row.request_id for row in rows}
    for request in await list_requests_by_ids(session, request_ids):
        await refresh_request_quality(session, request)
    await session.commit()
    return request_ids


class Trim(NamedTuple):
    """What a file lost so far, in ms: at the beginning, and in all."""

    start_ms: int
    removed_ms: int


async def trim_of(session: AsyncSession, path: str) -> Trim:
    """What was cut off this file, whichever of its rows knows."""
    found = await session.execute(
        select(func.max(Track.trim_start_ms), func.max(Track.trimmed_ms)).where(
            Track.file_path == path
        )
    )
    start, removed = found.one()
    return Trim(int(start or 0), int(removed or 0))


async def list_silent_tracks(
    session: AsyncSession,
    longer_than_ms: int,
    *,
    telegram_user_id: int | None = None,
    request_id: str | None = None,
) -> list[tuple[Track, Request]]:
    """Tracks with longer silence at an end that nobody chose to keep.

    The longest silence first; of a person or a request where one is given.
    """
    longest = _longest_silence()
    statement = (
        select(Track, Request)
        .join(Request, Request.id == Track.request_id)
        .where(
            Track.file_path.is_not(None),
            Track.silence_state.in_((SILENCE_MEASURED, SILENCE_OFFERED)),
            or_(
                Track.leading_silence_ms > longer_than_ms,
                Track.trailing_silence_ms > longer_than_ms,
            ),
        )
        .order_by(longest.desc(), Track.id)
    )
    if telegram_user_id is not None:
        statement = statement.where(Request.telegram_user_id == telegram_user_id)
    if request_id is not None:
        statement = statement.where(Track.request_id == request_id)
    return [(row[0], row[1]) for row in await session.execute(statement)]


def _longest_silence() -> Any:
    return func.coalesce(Track.leading_silence_ms, 0) + func.coalesce(
        Track.trailing_silence_ms, 0
    )


async def list_unmeasured_silence(session: AsyncSession) -> list[str]:
    """Files analyzed before the silence at their ends was measured as a whole."""
    rows = await session.scalars(
        select(Track.file_path)
        .where(
            Track.file_path.is_not(None),
            Track.audio_analyzed_at.is_not(None),
            Track.silence_state.is_(None),
        )
        .group_by(Track.file_path)
        .order_by(func.min(Track.id))
    )
    return [str(path) for path in rows]


async def store_silence(
    session: AsyncSession, path: str, leading_ms: int, trailing_ms: int
) -> None:
    """The whole length of the silence of a file that was measured anew."""
    await session.execute(
        update(Track)
        .where(Track.file_path == path, Track.silence_state.is_(None))
        .values(
            leading_silence_ms=leading_ms,
            trailing_silence_ms=trailing_ms,
            silence_state=SILENCE_MEASURED,
        )
    )
    await session.commit()


async def mark_silence(
    session: AsyncSession, paths: Collection[str], state: str
) -> None:
    """Remember what became of the silence of these files."""
    if paths:
        await session.execute(
            update(Track)
            .where(Track.file_path.in_(list(paths)))
            .values(silence_state=state)
        )
        await session.commit()
