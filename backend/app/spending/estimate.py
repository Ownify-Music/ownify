"""What the translation of a track is likely to take.

The average of the tracks this server translated with the same model lately;
until there are enough of them, a typical song.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.db import repository
from app.spending.ledger import Ledger

DAYS = 60
ENOUGH_TRACKS = 5
# calls, tokens in and out of a song of forty lines
TYPICAL = (1.0, 1200.0, 800.0)


@dataclass(frozen=True)
class TrackEstimate:
    """For one track; ``cost_usd`` is ``None`` without prices."""

    calls: float
    tokens: float
    cost_usd: float | None


class Estimates:
    """Reads the expected use from the ledger."""

    def __init__(
        self,
        settings: Settings,
        ledger: Ledger,
        session_factory: async_sessionmaker[AsyncSession],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._settings = settings
        self._ledger = ledger
        self._session_factory = session_factory
        self._clock = clock

    async def per_track(self) -> TrackEstimate:
        since = (self._clock() - timedelta(days=DAYS)).date().isoformat()
        async with self._session_factory() as session:
            tracks, *sums = await repository.sum_llm_calls_of_tracks(
                session, since, self._settings.llm_model
            )
        calls, prompt, completion = (
            TYPICAL if tracks < ENOUGH_TRACKS else (value / tracks for value in sums)
        )
        return TrackEstimate(
            round(calls, 2),
            round(prompt + completion),
            self._ledger.prices.cost(prompt, completion),
        )

    async def for_payload(self) -> dict[str, Any]:
        return asdict(await self.per_track())
