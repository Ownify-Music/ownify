"""What each call to the language model cost, and when it is enough for a day.

Every answered call becomes a row with its tokens and, when the prices are
set, its cost at that moment: a price changed later does not rewrite the past.
With a budget the translation pauses for everybody until midnight in ``TZ``
once the day has cost that much; the administrators hear of it at
:data:`WARN_PERCENT` and at 100 percent, each once a day.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.core.journal import current_work, record
from app.core.server_time import server_zone
from app.db import repository
from app.db.models import LlmCall

logger = logging.getLogger(__name__)

NOTIFICATION = "llm_budget"
WARN_PERCENT = 80
KEPT_DAYS = 400
_STATE = "llm_budget_told"


class AdminNotifier(Protocol):
    """Sends one message to every administrator."""

    async def __call__(
        self, notification_type: str, request_id: str, payload: Mapping[str, Any]
    ) -> bool: ...


@dataclass(frozen=True)
class Prices:
    """Dollars per million tokens; ``None`` = not known."""

    prompt: float | None
    completion: float | None

    @classmethod
    def of(cls, settings: Settings) -> Prices:
        return cls(settings.llm_price_input, settings.llm_price_output)

    @property
    def known(self) -> bool:
        return self.prompt is not None and self.completion is not None

    def cost(self, prompt_tokens: float, completion_tokens: float) -> float | None:
        if self.prompt is None or self.completion is None:
            return None
        spent = prompt_tokens * self.prompt + completion_tokens * self.completion
        return spent / 1_000_000


class Ledger:
    """Writes down the calls and holds the budget of the day."""

    def __init__(
        self,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        # set once there is a way to the bot
        self.tell_admins: AdminNotifier | None = None
        self._clock = clock
        self._zone = server_zone(settings.tz)
        self._day = ""
        self._spent = 0.0
        self._told = 0

    async def start(self) -> None:
        """Read what today cost so far; forget what is long past."""
        now = self._clock().astimezone(self._zone)
        self._day = now.date().isoformat()
        oldest = (now.date() - timedelta(days=KEPT_DAYS)).isoformat()
        async with self._session_factory() as session:
            await repository.prune_llm_calls(session, oldest)
            self._spent = await repository.llm_cost_of(session, self._day)
            told = await repository.get_server_state(session, _STATE)
        if isinstance(told, dict) and told.get("day") == self._day:
            self._told = int(told.get("percent") or 0)
        if self._settings.llm_daily_budget_usd > 0 and not self.prices.known:
            logger.warning(
                "LLM_DAILY_BUDGET_USD has no effect: set LLM_PRICE_INPUT and "
                "LLM_PRICE_OUTPUT"
            )

    @property
    def prices(self) -> Prices:
        return Prices.of(self._settings)

    @property
    def budget(self) -> float:
        """Dollars a day; 0 = no budget."""
        return self._settings.llm_daily_budget_usd if self.prices.known else 0.0

    @property
    def spent_today(self) -> float:
        self._roll_day()
        return self._spent

    @property
    def paused(self) -> bool:
        """Whether nothing more is translated today."""
        return 0 < self.budget <= self.spent_today

    async def add(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        duration_ms: int,
    ) -> None:
        """An answered call; whom it was for is known to the running task."""
        cost = self.prices.cost(prompt_tokens, completion_tokens)
        self._roll_day()
        self._spent += cost or 0.0
        record(
            "llm_call",
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=cost,
            duration_ms=duration_ms,
        )
        work = current_work()
        try:
            async with self._session_factory() as session:
                await repository.add_llm_call(
                    session,
                    LlmCall(
                        day=self._day,
                        telegram_user_id=work.telegram_user_id,
                        request_id=work.request_id,
                        track_id=work.track_id,
                        extension=work.extension,
                        model=model,
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        cost_usd=cost,
                    ),
                )
            await self._tell()
        except Exception:  # noqa: BLE001 - counting never stops the lyrics
            logger.warning("a call to the model is not written down", exc_info=True)

    async def _tell(self) -> None:
        """Warn the administrators once at each step of the day."""
        budget = self.budget
        if budget <= 0:
            return
        share = self._spent * 100 / budget
        step = 100 if share >= 100 else WARN_PERCENT if share >= WARN_PERCENT else 0
        if step == self._told:
            return
        # a budget that was raised is warned about anew
        rises, self._told = step > self._told, step
        async with self._session_factory() as session:
            await repository.set_server_state(
                session, _STATE, {"day": self._day, "percent": step}
            )
        if not rises or self.tell_admins is None:
            return
        logger.warning("the model cost %.4f of %.4f dollars today", self._spent, budget)
        await self.tell_admins(
            NOTIFICATION,
            "llm:budget",
            {"percent": step, "spent_usd": self._spent, "budget_usd": budget},
        )

    def _roll_day(self) -> None:
        today = self._clock().astimezone(self._zone).date().isoformat()
        if today != self._day:
            self._day, self._spent, self._told = today, 0.0, 0
