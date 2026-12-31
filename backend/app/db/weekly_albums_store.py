"""Rows of ``weekly_albums``: one album per ISO week.

Part of the repository (:mod:`app.db.repository` re-exports every public
name); callers pass in an ``AsyncSession``.
"""

from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WeeklyAlbum, _utc_now


async def get_weekly_album(session: AsyncSession, week: str) -> WeeklyAlbum | None:
    """The album of ``week`` ("2026-W53"), if one was chosen."""
    return await session.get(WeeklyAlbum, week)


async def list_weekly_albums(session: AsyncSession, limit: int) -> list[WeeklyAlbum]:
    """The latest ``limit`` albums, newest week first."""
    rows = await session.scalars(
        select(WeeklyAlbum).order_by(WeeklyAlbum.week.desc()).limit(limit)
    )
    return list(rows)


async def set_weekly_album(
    session: AsyncSession, week: str, *, artist: str, album: str, album_id: str
) -> WeeklyAlbum:
    """Store the album of ``week`` and commit; a second one replaces the first.

    Whether the week was announced stays as it is.
    """
    row = await session.get(WeeklyAlbum, week)
    if row is None:
        row = WeeklyAlbum(week=week)
        session.add(row)
    row.artist, row.album, row.album_id = artist, album, album_id
    row.chosen_at = _utc_now()
    await session.commit()
    return row


async def mark_weekly_album_announced(session: AsyncSession, week: str) -> None:
    """Record that the users were told, and commit."""
    await session.execute(
        update(WeeklyAlbum)
        .where(WeeklyAlbum.week == week)
        .values(announced_at=_utc_now())
    )
    await session.commit()
