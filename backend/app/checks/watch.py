"""Tells the administrators when something stops working, and when it is back.

One failure is often a restart, so the second in a row counts. What is down is
kept in the database: a restart of the backend tells nobody twice.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.admins import AdminNotice
from app.checks.board import CheckBoard, CheckResult, CheckState
from app.db import repository

logger = logging.getLogger(__name__)

TASK = "checks:watch"
DEGRADED = "service_degraded"
RECOVERED = "service_recovered"
FAILURES = 2
_STATE = "checks_down"


class CheckWatch:
    """Asks the watched checks every few minutes."""

    def __init__(
        self,
        board: CheckBoard,
        session_factory: async_sessionmaker[AsyncSession],
        tell_admins: AdminNotice,
        interval_minutes: float,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._board = board
        self._session_factory = session_factory
        self._tell = tell_admins
        self._seconds = interval_minutes * 60
        self._clock = clock
        self._failures: dict[str, int] = {}

    async def run(self) -> None:
        """Look for ever, unless that is switched off."""
        while self._seconds > 0:
            try:
                await self.look()
            except Exception:  # the next look may succeed
                logger.exception("the look at the services failed")
            await asyncio.sleep(self._seconds)

    async def look(self) -> None:
        """One look, and the messages it leads to."""
        results = await self._board.look_at_watched()
        async with self._session_factory() as session:
            stored = await repository.get_server_state(session, _STATE)
        down: dict[str, str] = dict(stored) if isinstance(stored, dict) else {}
        before = dict(down)
        for result in results:
            await self._follow(result, down)
        # a check that is gone was switched off, nothing recovered
        for key in set(down) - {result.key for result in results}:
            del down[key]
        if down != before:
            async with self._session_factory() as session:
                await repository.set_server_state(session, _STATE, down)

    async def _follow(self, result: CheckResult, down: dict[str, str]) -> None:
        key = result.key
        if result.answer.state is not CheckState.FAILED:
            self._failures.pop(key, None)
            if key in down and await self._send(
                RECOVERED, result, minutes=self._minutes_since(down[key])
            ):
                logger.info("%s works again", key)
                del down[key]
            return
        self._failures[key] = self._failures.get(key, 0) + 1
        if key in down or self._failures[key] < FAILURES:
            return
        logger.warning("%s does not work: %s", key, result.answer.code)
        # not delivered: the next look tries again
        if await self._send(
            DEGRADED,
            result,
            code=result.answer.code,
            params=dict(result.answer.params),
        ):
            down[key] = self._clock().isoformat()

    async def _send(self, kind: str, result: CheckResult, **more: Any) -> bool:
        return await self._tell(
            kind,
            f"check:{result.key}",
            {
                "check": result.name,
                "label": result.label,
                "extension": result.extension,
                **more,
            },
        )

    def _minutes_since(self, moment: str) -> int:
        try:
            since = self._clock() - datetime.fromisoformat(moment)
        except ValueError:
            return 0
        return max(0, round(since.total_seconds() / 60))
