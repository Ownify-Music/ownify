"""The tracks of a lyrics file: where it is and whether a user corrected it.

A lyrics file may belong to rows of several requests: what is said of it is
said of all of them. Part of the repository (:mod:`app.db.repository`); callers pass in an
``AsyncSession``.
"""

from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.lyrics_statuses import (
    LYRICS_SYNCED,
    LYRICS_TRANSLATED,
    LYRICS_TRANSLATED_LOW_QUALITY,
)
from app.db.models import Track, _utc_now


async def list_tracks_with_lyrics_file(session: AsyncSession, path: str) -> list[Track]:
    """Every row whose lyrics are in the file."""
    stmt = select(Track).where(Track.lyrics_file_path == path).order_by(Track.id)
    return list((await session.execute(stmt)).scalars())


async def mark_lyrics_edited(session: AsyncSession, path: str) -> None:
    """Remember that a line of the file was corrected by hand.

    A translation that was doubtful is one a person has looked at now.
    """
    for track in await list_tracks_with_lyrics_file(session, path):
        track.lyrics_edited_at = _utc_now()
        track.updated_at = track.lyrics_edited_at
        if track.lyrics_status == LYRICS_TRANSLATED_LOW_QUALITY:
            track.lyrics_status = LYRICS_TRANSLATED
    await session.commit()


async def lyrics_edited_at(session: AsyncSession, path: str) -> str | None:
    """When a line of the file was corrected last; ``None``: never."""
    stmt = select(func.max(Track.lyrics_edited_at)).where(
        Track.lyrics_file_path == path
    )
    return (await session.execute(stmt)).scalar_one()


async def forget_lyrics_edits(session: AsyncSession, path: str) -> None:
    """The corrected file is replaced (not committed here)."""
    await session.execute(
        update(Track)
        .where(Track.lyrics_file_path == path, Track.lyrics_edited_at.is_not(None))
        .values(lyrics_edited_at=None)
    )


async def move_lyrics_file(
    session: AsyncSession, old: str, new: str, kind: str = LYRICS_SYNCED
) -> int:
    """The file ``new`` takes the place of ``old``; how many rows had it."""
    done = await session.execute(
        update(Track)
        .where(Track.lyrics_file_path == old)
        .values(lyrics_file_path=new, lyrics_kind=kind, updated_at=_utc_now())
    )
    await session.commit()
    return done.rowcount
