"""What the core needs to work."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.checks.board import OFF, OK, Check, CheckAnswer, failed, warning
from app.config import Settings
from app.core.problems import Problem
from app.db import repository
from app.lyrics.lyrics_sites import sites_of

logger = logging.getLogger(__name__)

PROBE_SECONDS = 10.0
_STATE = "checked_at"
# a day that was missed, and some hours for a long night
BACKUP_AGE = timedelta(hours=50)


class CoreChecks:
    """The checks of the core, bound to its services."""

    def __init__(
        self,
        state: Any,
        settings: Settings,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        """``state`` is the application's, with every service on it."""
        self._state = state
        self._settings = settings
        self._clock = clock

    def __call__(self) -> Sequence[Check]:
        checks = [
            Check("bot", self.bot),
            Check("database", self.database, watched=True),
            Check("navidrome", self.navidrome, "Navidrome", watched=True),
            Check("translation", self.translation, watched=True),
            Check("lyrics", self.lyrics, watched=True),
            Check("disk", self.disk),
            Check("backups", self.backups, watched=True),
            Check("offsite", self.offsite, watched=True),
        ]
        directory = getattr(self._state, "remote_directory", None)
        for name in directory.names if directory is not None else ():
            checks.append(
                Check(f"extension-{name}", self._extension(name), name, watched=True)
            )
        return checks

    # ─── Our own ──────────────────────────────────────────────────────────────

    async def bot(self) -> CheckAnswer:
        settings = self._settings
        address = f"http://{settings.tg_bot_host}:{settings.tg_bot_internal_port}"
        answer = await self._get(f"{address}/health")
        return OK if answer is not None else failed(Problem.NO_ANSWER)

    async def database(self) -> CheckAnswer:
        sessions: async_sessionmaker[AsyncSession] = self._state.session_factory
        try:
            async with sessions() as session:
                await repository.set_server_state(
                    session, _STATE, self._clock().isoformat()
                )
        except Exception as error:  # noqa: BLE001 - whatever the driver raises
            logger.warning("the database cannot be written: %s", error)
            return failed(Problem.DATABASE_NOT_WRITABLE)
        return OK

    def _extension(self, name: str) -> Callable[[], Awaitable[CheckAnswer]]:
        async def ask() -> CheckAnswer:
            directory = self._state.remote_directory
            if await directory.refresh(name):
                return OK
            return failed(Problem.EXTENSION_UNAVAILABLE)

        return ask

    async def disk(self) -> CheckAnswer:
        storage = self._state.storage
        if storage.warn_below <= 0:
            return OFF
        return warning(Problem.DISK_LOW) if storage.is_low() else OK

    async def backups(self) -> CheckAnswer:
        if not self._settings.backup_enabled:
            return OFF
        newest: Path | None = self._state.backup_service.newest()
        if newest is None:
            return warning(Problem.BACKUP_MISSING)
        made = datetime.fromtimestamp(newest.stat().st_mtime, UTC)
        if self._clock() - made > BACKUP_AGE:
            return warning(Problem.BACKUP_MISSING)
        if await self._state.backup_care.last_test_failed():
            return failed(Problem.BACKUP_UNREADABLE)
        return OK

    async def offsite(self) -> CheckAnswer:
        """How the last copying went; it is tried again every hour."""
        care = self._state.backup_care
        if not self._settings.backup_enabled or not care.copies_offsite:
            return OFF
        problem = await care.offsite_problem()
        return failed(problem) if problem else OK

    # ─── Services beside us ───────────────────────────────────────────────────

    async def navidrome(self) -> CheckAnswer:
        client = self._state.navidrome_client
        if not client.username or not client.password:
            return failed(Problem.NAVIDROME_NO_LOGIN)
        accepted = await client.accepts_login()
        if accepted is None:
            return failed(Problem.NAVIDROME_UNAVAILABLE)
        return OK if accepted else failed(Problem.NAVIDROME_LOGIN_REJECTED)

    async def translation(self) -> CheckAnswer:
        """The language model; asking for its list of models costs nothing."""
        settings = self._settings
        if not settings.lyrics_translation_enabled:
            return OFF
        if not settings.llm_api_key.strip():
            return warning(Problem.LLM_NO_KEY)
        answer = await self._get(
            f"{settings.llm_base_url.rstrip('/')}/models",
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
        )
        if answer is None:
            return failed(Problem.LLM_NO_ANSWER)
        if answer.status_code in (401, 403):
            return failed(Problem.LLM_KEY_REJECTED)
        ledger = self._state.ledger
        if settings.llm_daily_budget_usd > 0 and not ledger.prices.known:
            return warning(Problem.BUDGET_WITHOUT_PRICES)
        return warning(Problem.TRANSLATION_PAUSED) if ledger.paused else OK

    async def lyrics(self) -> CheckAnswer:
        """One provider that answers is enough."""
        for site in sites_of(self._state.lyrics_provider.providers):
            if await self._get(site.address) is not None:
                return OK
        return failed(Problem.LYRICS_NO_ANSWER)

    async def _get(self, url: str, **options: Any) -> httpx.Response | None:
        """The answer, unless there is none or the server is broken."""
        client: httpx.AsyncClient = self._state.http_client
        try:
            answer = await client.get(url, timeout=PROBE_SECONDS, **options)
        except httpx.HTTPError as error:
            logger.warning("%s does not answer: %s", url, error)
            return None
        return answer if answer.status_code < 500 else None
