"""Tells the owner of the server once that the disk is running full."""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.library.storage import Storage

logger = logging.getLogger(__name__)

TASK = "storage:watch"
NOTIFICATION = "disk_low"
CHECK_SECONDS = 900.0
# so much above the limit must be free before the next warning
RECOVERED = 1.2
_STATE = "disk_low_told"


class DiskWatch:
    """Looks every quarter of an hour; remembers over a restart that it told."""

    def __init__(
        self,
        storage: Storage,
        session_factory: async_sessionmaker[AsyncSession],
        notifier: TgNotifier,
        owner_id: int | None,
    ) -> None:
        self._storage = storage
        self._session_factory = session_factory
        self._notifier = notifier
        self._owner_id = owner_id

    @property
    def enabled(self) -> bool:
        """Whether there is a limit and somebody to tell."""
        return self._storage.warn_below > 0 and self._owner_id is not None

    async def run(self) -> None:
        """Look for ever."""
        while True:
            try:
                await self.check()
            except Exception:  # the next look may succeed
                logger.exception("the look at the free space failed")
            await asyncio.sleep(CHECK_SECONDS)

    async def check(self) -> None:
        """One look: warn, or note that there is room again."""
        disk = self._storage.disk()
        if disk is None or self._owner_id is None:
            return
        async with self._session_factory() as session:
            told = bool(await repository.get_server_state(session, _STATE))
        limit = self._storage.warn_below
        if told and disk.free >= limit * RECOVERED:
            await self._remember(False)
        elif not told and disk.free < limit:
            logger.warning("only %d bytes are free on the disk", disk.free)
            if await self._notifier.notify(
                telegram_user_id=self._owner_id,
                notification_type=NOTIFICATION,
                request_id="storage:disk",
                payload={"free_bytes": disk.free, "total_bytes": disk.total},
            ):
                await self._remember(True)

    async def _remember(self, told: bool) -> None:
        async with self._session_factory() as session:
            await repository.set_server_state(session, _STATE, told)
