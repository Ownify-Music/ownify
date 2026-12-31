"""Lyrics and loudness of imported albums, a few at a time.

An archive may be thousands of albums. Scheduled at once they would stand in
front of everything anybody asks for meanwhile, for days; so only
:data:`AT_ONCE` of them are worked on, and the rest wait in the database.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.task_manager import TaskManager, audio_task, lyrics_task
from app.db import repository
from app.db.statuses import STATUS_PROCESSING_LYRICS
from app.pipeline.recovery import OWN_PACE_PREFIX
from app.pipeline.request_pipeline import RequestPipeline

logger = logging.getLogger(__name__)

TASK = "inbox:polish"
AT_ONCE = 3
_POLL_SECONDS = 1.0


class Polisher:
    """Takes the requests of imports from the library's folder to the end."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        pipeline: RequestPipeline,
        task_manager: TaskManager,
        *,
        poll_seconds: float = _POLL_SECONDS,
    ) -> None:
        self._session_factory = session_factory
        self._pipeline = pipeline
        self._tasks = task_manager
        self._poll = poll_seconds
        # each is tried once per start of the server
        self._tried: set[str] = set()
        self._more = False
        # requests in the library whose replaced files have no loudness yet
        self._unmeasured: set[str] = set()

    async def wake(self, measure: Iterable[str] = ()) -> None:
        """There may be new requests; also takes up what a restart cut off.

        ``measure`` are finished requests that need the loudness of new files.
        """
        self._more = True
        self._unmeasured.update(measure)
        if not self._tasks.is_running(TASK):
            await self._tasks.spawn(TASK, self.run(), supervisor=True)

    async def run(self) -> None:
        """Work until no request waits."""
        while self._more:
            self._more = False
            while waiting := await self._waiting():
                await asyncio.gather(*(self._polish(one) for one in waiting[:AT_ONCE]))
            while self._unmeasured:
                await self._measure(self._unmeasured.pop())

    async def _waiting(self) -> list[str]:
        async with self._session_factory() as session:
            ids = await repository.list_waiting_members(
                session, OWN_PACE_PREFIX, STATUS_PROCESSING_LYRICS
            )
        return [one for one in ids if one not in self._tried]

    async def _measure(self, request_id: str) -> None:
        name = audio_task(request_id)
        # one that runs already may have passed the file before it was replaced
        await self._gone(name)
        await self._pipeline.measure(request_id)
        await self._gone(name)

    async def _polish(self, request_id: str) -> None:
        self._tried.add(request_id)
        await self._pipeline.polish(request_id)
        await self._gone(lyrics_task(request_id), audio_task(request_id))

    async def _gone(self, *names: str) -> None:
        """Wait until none of the tasks runs."""
        while any(map(self._tasks.is_running, names)):
            await asyncio.sleep(self._poll)
