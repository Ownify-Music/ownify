"""What is under way for everybody: titles, progress and names.

Another person's request is only named here; its page stays closed.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.people import People, display_names
from app.api.deps import (
    get_active_statuses,
    get_people,
    get_progress_reporter,
    get_session_factory,
    verify_internal_token,
    verify_tma_user,
)
from app.api.people_schemas import EveryonesQueue, EveryonesRequest
from app.core.tg_notifier import card_track_title
from app.core.tma_auth import TmaUser
from app.db import repository

router = APIRouter()

LIMIT = 100


class QueueOfEveryone:
    """Reads the queue for one of the people."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession] = Depends(
            get_session_factory
        ),
        reporter: Any | None = Depends(get_progress_reporter),
        active: tuple[str, ...] = Depends(get_active_statuses),
        people: People = Depends(get_people),
    ) -> None:
        self._session_factory = session_factory
        self._reporter = reporter
        self._active = active
        self._people = people

    async def read(self, reader: int, limit: int) -> EveryonesQueue:
        async with self._session_factory() as session:
            rows = await repository.list_queue_requests(session, None, self._active)
        shown = rows[:limit]
        names = display_names(self._people, (row.telegram_user_id for row in shown))
        return EveryonesQueue(
            total=len(rows),
            items=[self._item(row, reader, names) for row in shown],
        )

    def _item(self, row: Any, reader: int, names: dict[int, str]) -> EveryonesRequest:
        own = row.telegram_user_id == reader
        percent = self._reporter.get_last_percent(row.id) if self._reporter else None
        return EveryonesRequest(
            request_id=row.id if own else None,
            own=own,
            person=None if own else names.get(row.telegram_user_id),
            status=row.status,
            request_type=row.request_type or "album",
            artist_name=row.artist_name,
            album_name=row.album_name,
            track_title=card_track_title(row),
            percent=percent,
            created_at=row.created_at,
        )


@router.get(
    "/queue",
    response_model=EveryonesQueue,
    dependencies=[Depends(verify_internal_token)],
    tags=["requests"],
)
async def read_queue(
    telegram_user_id: int,
    limit: int = Query(default=15, ge=1, le=LIMIT),
    queue: QueueOfEveryone = Depends(),
) -> EveryonesQueue:
    """What is under way for everybody, newest first."""
    return await queue.read(telegram_user_id, limit)


@router.get("/tma/queue/everyone", response_model=EveryonesQueue, tags=["tma"])
async def tma_read_queue(
    user: TmaUser = Depends(verify_tma_user), queue: QueueOfEveryone = Depends()
) -> EveryonesQueue:
    """What is under way for everybody, newest first."""
    return await queue.read(user.id, LIMIT)
