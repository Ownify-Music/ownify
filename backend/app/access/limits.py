"""How much one person may ask of the server.

The settings of the server say how many requests a day, how many at once and
how many tokens of the language model a day; an administrator may set other
numbers for a person. Zero is no limit, and administrators have none. A day
begins at midnight in ``TZ``.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Callable, Iterable, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.people import People
from app.config import Settings
from app.core.server_time import server_zone
from app.db import repository

logger = logging.getLogger(__name__)

DAILY_LIMIT = "daily_limit"
ACTIVE_LIMIT = "active_limit"


@dataclass(frozen=True)
class PersonLimits:
    """Zero is no limit."""

    requests_per_day: int = 0
    active_requests: int = 0
    llm_tokens_per_day: int = 0


@dataclass(frozen=True)
class DayUse:
    """What a person used today, and what runs for them now."""

    requests: int = 0
    active: int = 0
    llm_tokens: int = 0


class RequestLimitError(Exception):
    """No further request now; ``code`` says which limit is reached."""

    def __init__(self, code: str, limit: int) -> None:
        super().__init__(f"{code}: {limit}")
        self.code = code
        self.limit = limit


class DayBudget(Protocol):
    """The server's budget for the language model."""

    @property
    def paused(self) -> bool: ...


class TokenMeter:
    """The tokens of one person on one day, shared by everything that runs."""

    def __init__(self, day: str, used: int, limit: Callable[[], int]) -> None:
        self.day = day
        self.used = used
        self._limit = limit
        # not written to the database yet
        self.unsaved_calls = 0
        self.unsaved_tokens = 0

    @property
    def spent(self) -> bool:
        limit = self._limit()
        return 0 < limit <= self.used

    def add(self, tokens: int) -> None:
        self.used += tokens
        self.unsaved_calls += 1
        self.unsaved_tokens += tokens


class Limits:
    """Counts what people use and says when it is enough."""

    def __init__(
        self,
        settings: Settings,
        people: People,
        session_factory: async_sessionmaker[AsyncSession],
        active_statuses: Sequence[str],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        budget: DayBudget | None = None,
    ) -> None:
        """Bind what is counted and how.

        Args:
            active_statuses: Those in which the server works on a request.
            budget: What the server may spend a day on everybody together.
        """
        self._budget = budget
        self._settings = settings
        self._people = people
        self._session_factory = session_factory
        self._active = tuple(active_statuses)
        self._clock = clock
        self._zone = server_zone(settings.tz)
        self._meters: dict[int, TokenMeter] = {}
        # one new request of a person at a time: see request_turn
        self._turns: dict[int, asyncio.Lock] = {}

    @property
    def paused(self) -> bool:
        """Whether nothing is translated for anybody today."""
        return self._budget is not None and self._budget.paused

    def of(self, telegram_user_id: int) -> PersonLimits:
        """What applies to this person."""
        if self._people.is_admin(telegram_user_id):
            return PersonLimits()
        own = self._people.limits_of(telegram_user_id)
        settings = self._settings
        return PersonLimits(
            requests_per_day=_first(own[0], settings.user_max_requests_per_day),
            active_requests=_first(own[1], settings.user_max_active_requests),
            llm_tokens_per_day=_first(own[2], settings.user_max_llm_tokens_per_day),
        )

    @asynccontextmanager
    async def request_turn(self, telegram_user_id: int) -> AsyncIterator[None]:
        """Make a request inside: it is counted before the next one is checked.

        Raises:
            RequestLimitError: enough for today, or for the moment.
        """
        async with self._turns.setdefault(telegram_user_id, asyncio.Lock()):
            await self.check_request(telegram_user_id)
            yield

    async def check_request(self, telegram_user_id: int) -> None:
        """Whether they may make another request now.

        Raises:
            RequestLimitError: enough for today, or for the moment.
        """
        limits = self.of(telegram_user_id)
        if not (limits.requests_per_day or limits.active_requests):
            return
        requests, active = (await self._requests([telegram_user_id])).get(
            telegram_user_id, (0, 0)
        )
        if 0 < limits.requests_per_day <= requests:
            raise RequestLimitError(DAILY_LIMIT, limits.requests_per_day)
        if 0 < limits.active_requests <= active:
            raise RequestLimitError(ACTIVE_LIMIT, limits.active_requests)

    async def use_today(self, user_ids: Iterable[int]) -> dict[int, DayUse]:
        """The use of each of these people."""
        ids = list(user_ids)
        requests = await self._requests(ids)
        async with self._session_factory() as session:
            tokens = await repository.list_llm_usage(session, self._today())
        use = {}
        for user_id in ids:
            made, active = requests.get(user_id, (0, 0))
            meter = self._current_meter(user_id)
            used = meter.used if meter is not None else tokens.get(user_id, 0)
            use[user_id] = DayUse(requests=made, active=active, llm_tokens=used)
        return use

    async def meter(self, telegram_user_id: int) -> TokenMeter:
        """What counts this person's tokens today."""
        meter = self._current_meter(telegram_user_id)
        if meter is not None:
            return meter
        await self.save(telegram_user_id)  # what is left of yesterday
        day = self._today()
        async with self._session_factory() as session:
            used = (await repository.list_llm_usage(session, day)).get(
                telegram_user_id, 0
            )
        # another run may have made it meanwhile
        meter = self._current_meter(telegram_user_id)
        if meter is None:
            meter = TokenMeter(
                day, used, lambda: self.of(telegram_user_id).llm_tokens_per_day
            )
            self._meters[telegram_user_id] = meter
        return meter

    async def save(self, telegram_user_id: int) -> None:
        """Write down what was counted (best effort)."""
        meter = self._meters.get(telegram_user_id)
        if meter is None or not meter.unsaved_calls:
            return
        calls, tokens = meter.unsaved_calls, meter.unsaved_tokens
        meter.unsaved_calls = meter.unsaved_tokens = 0
        try:
            async with self._session_factory() as session:
                await repository.add_llm_usage(
                    session, meter.day, telegram_user_id, calls, tokens
                )
        except Exception:  # noqa: BLE001 - counting never stops the lyrics
            meter.unsaved_calls += calls
            meter.unsaved_tokens += tokens
            logger.warning("token use not written", exc_info=True)

    def _current_meter(self, telegram_user_id: int) -> TokenMeter | None:
        meter = self._meters.get(telegram_user_id)
        return meter if meter is not None and meter.day == self._today() else None

    async def _requests(self, user_ids: list[int]) -> dict[int, tuple[int, int]]:
        midnight = self._now().replace(hour=0, minute=0, second=0, microsecond=0)
        async with self._session_factory() as session:
            return await repository.count_requests_of(
                session,
                user_ids,
                since=midnight.astimezone(UTC).isoformat(),
                active_statuses=self._active,
            )

    def _now(self) -> datetime:
        return self._clock().astimezone(self._zone)

    def _today(self) -> str:
        return self._now().date().isoformat()


def _first(own: int | None, of_server: int) -> int:
    return of_server if own is None else own
