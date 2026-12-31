"""What became of the files of the inbox, and the requests an import made.

Part of the repository (:mod:`app.db.repository`); callers pass in an
``AsyncSession``.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.deletion_store import _chunks
from app.db.models import InboxFile, Request, Track, _utc_now


@dataclass(frozen=True)
class SeenFile:
    """A file as it was when an import met it."""

    path: str
    size: int
    modified_ns: int
    outcome: str


async def list_seen_files(
    session: AsyncSession, paths: Collection[str]
) -> dict[str, SeenFile]:
    """Those of ``paths`` that an import met before."""
    seen: dict[str, SeenFile] = {}
    for part in _chunks(paths):
        for row in await session.scalars(
            select(InboxFile).where(InboxFile.path.in_(part))
        ):
            seen[row.path] = SeenFile(row.path, row.size, row.modified_ns, row.outcome)
    return seen


async def remember_seen_files(session: AsyncSession, files: Iterable[SeenFile]) -> None:
    """Keep what became of files, and commit."""
    now = _utc_now()
    for file in files:
        await session.merge(
            InboxFile(
                path=file.path,
                size=file.size,
                modified_ns=file.modified_ns,
                outcome=file.outcome,
                seen_at=now,
            )
        )
    await session.commit()


async def list_seen_paths(session: AsyncSession, prefix: str) -> list[str]:
    """The remembered files below a folder (``prefix`` ends with a separator)."""
    stmt = select(InboxFile.path).where(
        InboxFile.path.startswith(prefix, autoescape=True)
    )
    return list(await session.scalars(stmt))


async def forget_seen_files(session: AsyncSession, paths: Collection[str]) -> None:
    """Forget files that are gone, and commit."""
    for part in _chunks(paths):
        await session.execute(delete(InboxFile).where(InboxFile.path.in_(part)))
    await session.commit()


async def list_album_files(
    session: AsyncSession, artist_name: str, album_name: str
) -> list[str]:
    """The library's files of an album, wherever they are."""
    stmt = (
        select(Track.file_path)
        .join(Request, Request.id == Track.request_id)
        .where(Request.artist_name == artist_name, Request.album_name == album_name)
        .where(Track.file_path.is_not(None))
        .distinct()
    )
    return [path for path in await session.scalars(stmt) if path]


async def list_waiting_members(
    session: AsyncSession, parent_prefix: str, status: str
) -> list[str]:
    """Ids of the requests of such parents that are in ``status``, oldest first."""
    stmt = (
        select(Request.id)
        .where(Request.parent_request_id.startswith(parent_prefix, autoescape=True))
        .where(Request.status == status)
        .order_by(Request.created_at.asc())
    )
    return list(await session.scalars(stmt))
