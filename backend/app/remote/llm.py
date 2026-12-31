"""The core's language model for the containers, each within its daily limit."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, date, datetime

from app.config import Settings
from app.core.journal import working_on
from app.lyrics.llm_client import LlmBudget, LlmClient
from app.remote.protocol import LlmRequest

logger = logging.getLogger(__name__)


class LlmNotConfiguredError(Exception):
    """The server has no key for a language model."""


def _today() -> date:
    return datetime.now(UTC).date()


class RemoteLlm:
    """Passes a container's request to the core's client.

    The count is in memory, like the core's own daily limit: a restart starts
    a fresh one.
    """

    def __init__(
        self,
        client: LlmClient,
        settings: Settings,
        clock: Callable[[], date] = _today,
    ) -> None:
        self._client = client
        self._configured = bool(settings.llm_api_key.strip())
        self._limit = settings.extension_llm_daily_limit
        self._timeout = settings.llm_timeout_seconds
        self._clock = clock
        self._day = clock()
        self._budgets: dict[str, LlmBudget] = {}

    async def answer(self, name: str, request: LlmRequest) -> str:
        """The model's text.

        Raises:
            LlmNotConfiguredError: there is no key.
            LlmCallLimitError: the container's or the server's day is spent.
            ExternalServiceError: the model does not answer.
        """
        if not self._configured:
            raise LlmNotConfiguredError
        budget = self._budget(name)
        with working_on(extension=name):
            text = await self._client.chat_completion(
                request.system,
                request.user,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                timeout=self._timeout,
                budget=budget,
            )
        logger.info("extension %r: %d LLM calls today", name, budget.used)
        return text

    def _budget(self, name: str) -> LlmBudget:
        today = self._clock()
        if today != self._day:
            self._day = today
            self._budgets.clear()
        return self._budgets.setdefault(name, LlmBudget(self._limit))
