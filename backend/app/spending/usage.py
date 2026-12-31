"""How much the language model was used, for the people of the server."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.server_time import server_zone
from app.db import repository
from app.spending.ledger import Ledger


@dataclass(frozen=True)
class Use:
    """Calls, tokens and what is known of their cost."""

    calls: int = 0
    tokens: int = 0
    cost_usd: float | None = None


class Usage:
    """Reads the ledger by calendar day, week (from Monday) and month."""

    def __init__(
        self,
        ledger: Ledger,
        session_factory: async_sessionmaker[AsyncSession],
        tz: str,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._ledger = ledger
        self._session_factory = session_factory
        self._zone = server_zone(tz)
        self._clock = clock

    async def of_person(self, telegram_user_id: int) -> dict[str, Any]:
        """What was translated for one person."""
        async with self._session_factory() as session:
            return {
                name: await _total(session, since, telegram_user_id)
                for name, since in self._periods()
            }

    async def of_server(
        self, names: Callable[[Iterable[int]], dict[int, str]]
    ) -> dict[str, Any]:
        """All of it; who and what used it since the first of the month."""
        periods = self._periods()
        month = periods[-1][1]
        async with self._session_factory() as session:
            totals = {name: await _total(session, since) for name, since in periods}
            people = await repository.sum_llm_calls(session, month, "telegram_user_id")
            modules = await repository.sum_llm_calls(session, month, "extension")
            models = await repository.sum_llm_calls(session, month, "model")
        known = names([key for key, _ in people if key is not None])
        ledger = self._ledger
        return {
            **totals,
            "budget_usd": ledger.budget or None,
            "spent_today_usd": ledger.spent_today if ledger.prices.known else None,
            "paused": ledger.paused,
            "people": [
                {"telegram_user_id": key, "name": known.get(key), "use": Use(*use)}
                for key, use in people
                if key is not None
            ],
            "extensions": [
                {"name": key, "use": Use(*use)}
                for key, use in modules
                if key is not None
            ],
            "models": [{"name": key, "use": Use(*use)} for key, use in models],
        }

    def _periods(self) -> list[tuple[str, str]]:
        today: date = self._clock().astimezone(self._zone).date()
        monday = today - timedelta(days=today.weekday())
        return [
            ("today", today.isoformat()),
            ("week", monday.isoformat()),
            ("month", today.replace(day=1).isoformat()),
        ]


async def _total(
    session: AsyncSession, since: str, telegram_user_id: int | None = None
) -> Use:
    rows = await repository.sum_llm_calls(
        session, since, telegram_user_id=telegram_user_id
    )
    return Use(*rows[0][1]) if rows else Use()
