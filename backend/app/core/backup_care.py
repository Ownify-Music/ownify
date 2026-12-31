"""What happens to the archives after they are made.

Once an hour: the newest one is tried out when that is due, and copies outside
the house are brought up to date. How it went is kept in the database for the
configuration check.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.core.backup import DATABASE_ARCNAME, BackupService
from app.core.backup_test import UnreadableArchiveError, test_archive
from app.core.offsite import OffsiteCopies, OffsiteError, OffsiteUnreachableError
from app.core.problems import Problem
from app.db import repository

logger = logging.getLogger(__name__)

TASK = "backup:care"
LOOK_SECONDS = 3600.0
# the first archive of a new server is made right after the start
FIRST_LOOK_SECONDS = 120.0
_TESTED = "backup_tested"
_COPIED = "backup_copied"


class BackupCare:
    """Tries the archives out and copies them away."""

    def __init__(
        self,
        settings: Settings,
        backups: BackupService,
        offsite: OffsiteCopies,
        session_factory: async_sessionmaker[AsyncSession],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._every = timedelta(days=settings.backup_test_days)
        self._backups = backups
        self._offsite = offsite
        self._session_factory = session_factory
        self._clock = clock

    @property
    def copies_offsite(self) -> bool:
        return self._offsite.enabled

    async def run(self) -> None:
        """Look for ever."""
        await asyncio.sleep(FIRST_LOOK_SECONDS)
        while True:
            for step in (self.test_newest, self.copy_offsite):
                try:
                    await step()
                except Exception:  # the next look may succeed
                    logger.exception("the care of the backups failed")
            await asyncio.sleep(LOOK_SECONDS)

    async def test_newest(self) -> None:
        """Try the newest archive out, if the last try is long enough ago."""
        archive = self._backups.newest()
        if archive is None or not self._every:
            return
        last = await self._read(_TESTED)
        # one that failed is tried again as soon as there is another
        if last.get("archive") == archive.name:
            return
        if last.get("ok") and not self._is_due(last.get("at")):
            return
        try:
            count = await asyncio.to_thread(test_archive, archive, DATABASE_ARCNAME)
        except UnreadableArchiveError as error:
            logger.error("the backup cannot be put back: %s", error)
            ok = False
        else:
            logger.info("backup %s is good: %d databases", archive.name, count)
            ok = True
        await self._write(_TESTED, archive=archive.name, ok=ok)

    async def copy_offsite(self) -> None:
        """Bring the copies outside the house up to date."""
        if not self._offsite.enabled:
            return
        problem: Problem | None = None
        try:
            await self._offsite.sync(self._backups.archives())
        except OffsiteUnreachableError as error:
            logger.warning("offsite: %s", error)
            problem = Problem.OFFSITE_NO_ANSWER
        except OffsiteError as error:
            logger.warning("offsite: %s", error)
            problem = Problem.OFFSITE_FAILED
        await self._write(_COPIED, problem=problem and str(problem))

    async def last_test_failed(self) -> bool:
        return (await self._read(_TESTED)).get("ok") is False

    async def offsite_problem(self) -> str | None:
        """Why the last copying did not work."""
        return (await self._read(_COPIED)).get("problem")

    def _is_due(self, moment: Any) -> bool:
        try:
            return self._clock() - datetime.fromisoformat(str(moment)) >= self._every
        except ValueError:
            return True

    async def _read(self, key: str) -> Mapping[str, Any]:
        async with self._session_factory() as session:
            value = await repository.get_server_state(session, key)
        return value if isinstance(value, dict) else {}

    async def _write(self, key: str, **values: Any) -> None:
        async with self._session_factory() as session:
            await repository.set_server_state(
                session, key, {**values, "at": self._clock().isoformat()}
            )
