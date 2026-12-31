"""Rows of files that leave the library, and the server's small values.

Part of the repository (:mod:`app.db.repository`); callers pass in an
``AsyncSession``.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator, Sequence
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Request, ServerState, Track, _utc_now
from app.pipeline.audio_format import AudioFormat, any_lossy, audio_quality

# SQLite limits the number of values in one statement
_CHUNK = 400


def _chunks(values: Collection[Any]) -> Iterator[Sequence[Any]]:
    ordered = list(values)
    for start in range(0, len(ordered), _CHUNK):
        yield ordered[start : start + _CHUNK]


async def list_tracks_of_files(
    session: AsyncSession, paths: Collection[str]
) -> list[Track]:
    """Every row that points at one of the files, whoever requested it."""
    rows: list[Track] = []
    for part in _chunks(paths):
        rows.extend(
            await session.scalars(select(Track).where(Track.file_path.in_(part)))
        )
    return rows


async def list_requests_by_ids(
    session: AsyncSession, request_ids: Collection[str]
) -> list[Request]:
    """The requests with these ids, in no particular order."""
    rows: list[Request] = []
    for part in _chunks(request_ids):
        rows.extend(await session.scalars(select(Request).where(Request.id.in_(part))))
    return rows


def _row_format(track: Track) -> AudioFormat | None:
    if not track.codec:
        return None
    return AudioFormat(
        codec=track.codec,
        lossless=not track.lossy,
        bit_depth=track.bit_depth,
        sample_rate=track.sample_rate,
        bitrate_kbps=track.bitrate_kbps,
    )


async def refresh_request_quality(session: AsyncSession, request: Request) -> bool:
    """Write the quality of the files a request still has; ``False``: it has none.

    Nothing is committed.
    """
    rows = list(
        await session.scalars(
            select(Track).where(
                Track.request_id == request.id, Track.file_path.is_not(None)
            )
        )
    )
    request.updated_at = _utc_now()
    if not rows:
        return False
    formats = [_row_format(row) for row in rows]
    if any(formats):
        request.audio_quality = audio_quality(formats)
        request.lossy = any_lossy(formats)
    return True


async def forget_deleted_files(session: AsyncSession, paths: Collection[str]) -> None:
    """Remove the rows of deleted files; a request without files says so."""
    rows = await list_tracks_of_files(session, paths)
    request_ids = {row.request_id for row in rows}
    for part in _chunks([row.id for row in rows]):
        await session.execute(
            delete(Track)
            .where(Track.id.in_(part))
            .execution_options(synchronize_session=False)
        )
    session.expire_all()
    for request in await list_requests_by_ids(session, request_ids):
        # an album that lost a track is not what was analyzed any more
        request.gapless_verified = None
        if not await refresh_request_quality(session, request):
            request.deleted_at = _utc_now()
            request.audio_quality = None
            request.lossy = False
    await session.commit()


async def get_server_state(session: AsyncSession, key: str) -> Any:
    """A small value the server keeps over restarts; ``None``: never written."""
    row = await session.get(ServerState, key)
    return row.value if row else None


async def set_server_state(session: AsyncSession, key: str, value: Any) -> None:
    """Keep ``value`` (JSON) under ``key``."""
    await session.merge(ServerState(key=key, value=value, updated_at=_utc_now()))
    await session.commit()
