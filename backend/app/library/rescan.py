"""One scan of the player's library for everything that finishes together.

Whoever changed files asks here instead of asking Navidrome: with
:meth:`LibraryRescan.soon` when nobody waits for the result, with
:meth:`LibraryRescan.now` when somebody does. The first call after a quiet
time scans at once; what follows within ``window`` seconds shares one scan at
the end of them. A change made while Navidrome is scanning may have come too
late for the scan that is running, so one more follows it.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections.abc import Awaitable, Callable

from app.core.errors import ExternalServiceError
from app.core.navidrome_client import NavidromeClient

logger = logging.getLogger(__name__)

POLL_SECONDS = 5.0
# a player that does not answer must not hold up the shutdown
STOP_SECONDS = 5.0
# a scan that takes longer is not waited for: the next one catches up
LONGEST_SCAN_SECONDS = 3600.0


class LibraryRescan:
    """Decides when Navidrome is asked to scan; never raises."""

    def __init__(
        self,
        navidrome: NavidromeClient,
        window: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        """``window`` is in seconds; ``0`` means a scan for every call."""
        self._navidrome = navidrome
        self._window = window
        self._clock = clock
        self._sleep = sleep
        self._asked_at: float | None = None
        self._due: asyncio.Task[None] | None = None

    async def soon(self) -> None:
        """Have the library scanned within the window."""
        if self._due is not None:
            return
        wait = self._window_left()
        if wait > 0:
            self._later(wait)
        else:
            await self.now()

    async def now(self) -> bool:
        """Have the library scanned at once; whether Navidrome agreed."""
        self._forget_due()
        self._asked_at = self._clock()
        if await self._scanning():
            self._later(self._window)
            return True
        return await self._navidrome.start_scan()

    async def stop(self) -> None:
        """Ask for the scan that is still due before the backend goes."""
        if self._due is not None:
            self._forget_due()
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(STOP_SECONDS):
                    await self._navidrome.start_scan()

    def _window_left(self) -> float:
        if self._asked_at is None:
            return 0.0
        return self._asked_at + self._window - self._clock()

    def _later(self, wait: float) -> None:
        if self._due is None:
            self._due = asyncio.create_task(self._scan_after(wait))

    def _forget_due(self) -> None:
        if self._due is not None:
            self._due.cancel()
            self._due = None

    async def _scan_after(self, wait: float) -> None:
        await self._sleep(wait)
        for _ in range(int(LONGEST_SCAN_SECONDS / POLL_SECONDS)):
            if not await self._scanning():
                break
            await self._sleep(POLL_SECONDS)
        # what changes from here on needs a scan of its own
        self._due = None
        self._asked_at = self._clock()
        await self._navidrome.start_scan()

    async def _scanning(self) -> bool:
        if not self._navidrome.scan_trigger_enabled:
            return False
        try:
            return bool((await self._navidrome.get_scan_status())["scanning"])
        except ExternalServiceError as error:
            logger.debug("navidrome: scan status unknown: %s", error)
            return False
