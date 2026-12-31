"""Asynchronous client for OpenAI-compatible chat completion endpoints.

Cost guards live here, at the only place that actually sends requests: every
HTTP attempt — including the client's own transport retries and every
attempt of the translator's corrective retry loop — is counted against the
caller's per-request :class:`LlmBudget` and a process-wide daily limit, and
a process-wide semaphore caps concurrent requests across all lyrics runs.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Mapping
from datetime import UTC, date, datetime
from typing import Any, Protocol

import httpx

from app.core.errors import ExternalServiceError
from app.core.journal import record

logger = logging.getLogger(__name__)


class LlmCallLimitError(ExternalServiceError):
    """An LLM call was refused before it was sent: a call budget is spent."""


class TokenLimitError(LlmCallLimitError):
    """The person the call is for has used up the tokens of the day."""


class Meter(Protocol):
    """Counts the tokens of one person."""

    @property
    def spent(self) -> bool: ...

    def add(self, tokens: int) -> None: ...


class SpendingLedger(Protocol):
    """Writes down what the calls cost (:class:`app.spending.ledger.Ledger`)."""

    @property
    def paused(self) -> bool: ...

    async def add(
        self, model: str, prompt_tokens: int, completion_tokens: int, duration_ms: int
    ) -> None: ...


class LlmBudget:
    """Per-request LLM-call budget (``LYRICS_MAX_LLM_CALLS``).

    Counts HTTP requests to the LLM provider, not tracks: :class:`LlmClient`
    reserves one call before every attempt it sends. A non-positive limit
    disables the guard (unlimited calls). Taking a call is a check-then-increment
    that never awaits, which is atomic under asyncio.
    """

    __slots__ = ("_limit", "meter", "used")

    def __init__(self, limit: int, meter: Meter | None = None) -> None:
        """``meter`` counts the tokens of the person the calls are made for."""
        self._limit = limit
        self.meter = meter
        self.used = 0

    @property
    def limit(self) -> int:
        """Configured call limit (non-positive means unlimited)."""
        return self._limit

    @property
    def exhausted(self) -> bool:
        """Whether every budgeted call has been consumed."""
        return self._limit > 0 and self.used >= self._limit

    def try_take(self) -> bool:
        """Reserve one LLM call; ``False`` when the budget is exhausted."""
        if self.exhausted:
            return False
        self.used += 1
        return True


class LlmClient:
    """Minimal client for any OpenAI-compatible ``POST /chat/completions`` API.

    Only chat-completions features are used, so the provider stays swappable
    through configuration alone (base URL, API key, model name). Transient
    failures — connect errors, timeouts, HTTP 429 and 5xx — are retried with
    exponential backoff; everything else fails fast with
    :class:`~app.core.errors.ExternalServiceError`.

    Every attempt first reserves one call from the caller's budget (when
    given) and from the process-wide daily limit; a refused reservation raises
    :class:`LlmCallLimitError` without sending anything. At most
    ``max_concurrency`` requests are in flight at once, process-wide.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        http_client: httpx.AsyncClient | None = None,
        max_retries: int = 2,
        *,
        max_concurrency: int = 4,
        daily_call_limit: int = 0,
        ledger: SpendingLedger | None = None,
    ) -> None:
        """Initialize a client with the API base URL, key and model name.

        Args:
            max_concurrency: Process-wide cap on in-flight requests.
            daily_call_limit: Process-wide cap on requests per UTC day
                (in memory — a restart starts a fresh count); non-positive
                disables it.
            ledger: Told of every answered call; no call is made while its
                budget of the day is spent.
        """
        self._ledger = ledger
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._http_client = http_client or httpx.AsyncClient()
        self._owns_http_client = http_client is None
        self._max_attempts = max(1, max_retries + 1)
        self._semaphore = asyncio.Semaphore(max(1, max_concurrency))
        self._daily_call_limit = daily_call_limit
        self._day: date | None = None
        self._day_calls = 0

    def _roll_day(self) -> None:
        """Reset the daily counter when the UTC date changes."""
        today = datetime.now(UTC).date()
        if self._day != today:
            self._day = today
            self._day_calls = 0

    def _reserve_call(self, budget: LlmBudget | None) -> None:
        """Reserve one call from the request budget and the daily limit.

        Raises:
            LlmCallLimitError: When either limit is already spent; nothing is
                consumed in that case.
        """
        if budget is not None and budget.meter is not None and budget.meter.spent:
            raise TokenLimitError(
                "the person's LLM tokens of the day are used up",
                details={"limit": "tokens"},
            )
        if self._ledger is not None and self._ledger.paused:
            raise TokenLimitError(
                "the server's LLM budget of the day is spent",
                details={"limit": "cost"},
            )
        self._roll_day()
        if 0 < self._daily_call_limit <= self._day_calls:
            raise LlmCallLimitError(
                f"daily LLM call limit reached ({self._day_calls}/"
                f"{self._daily_call_limit})",
                details={"limit": "daily"},
            )
        if budget is not None and not budget.try_take():
            raise LlmCallLimitError(
                f"per-request LLM call budget exhausted ({budget.used}/{budget.limit})",
                details={"limit": "request"},
            )
        self._day_calls += 1

    async def __aenter__(self) -> LlmClient:
        """Return this client for async context-manager usage."""
        return self

    async def __aexit__(self, *args: object) -> None:
        """Close the HTTP client when it was created by this instance."""
        await self.close()

    async def close(self) -> None:
        """Close the internally owned HTTP client."""
        if self._owns_http_client:
            await self._http_client.aclose()
            self._owns_http_client = False

    async def chat_completion(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: int = 4000,
        timeout: float = 120.0,
        budget: LlmBudget | None = None,
    ) -> str:
        """Run a single chat completion and return the assistant message text.

        Sends a two-message conversation (system + user) using the configured
        model, ``temperature``, ``max_tokens`` and a per-request ``timeout``.
        Token usage reported by the provider is logged when present. Raises
        ``ExternalServiceError`` on persistent transport/server errors,
        non-retryable HTTP statuses, invalid JSON or an empty completion, and
        :class:`LlmCallLimitError` when ``budget`` or the daily limit refuses
        the next attempt.
        """
        url = f"{self._base_url}/chat/completions"
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {"Authorization": f"Bearer {self._api_key}"}
        for attempt in range(1, self._max_attempts + 1):
            self._reserve_call(budget)
            started = time.monotonic()
            try:
                response = await self._post(
                    url, json=payload, headers=headers, timeout=timeout
                )
            except (httpx.TimeoutException, httpx.RequestError) as error:
                if attempt >= self._max_attempts:
                    raise ExternalServiceError(
                        f"LLM request failed after {attempt} attempts: {error}",
                        details={"url": url, "model": self._model},
                    ) from error
                delay = self._backoff(attempt)
                logger.warning(
                    "LLM transport error on attempt %d/%d: %s; retrying in %.1fs",
                    attempt,
                    self._max_attempts,
                    error,
                    delay,
                )
                await asyncio.sleep(delay)
                continue

            if response.status_code == 429 or 500 <= response.status_code < 600:
                if attempt >= self._max_attempts:
                    raise ExternalServiceError(
                        f"LLM returned HTTP {response.status_code} after {attempt} attempts",
                        details={"url": url, "body": response.text},
                    )
                delay = self._backoff(attempt)
                logger.warning(
                    "LLM HTTP %d on attempt %d/%d; retrying in %.1fs",
                    response.status_code,
                    attempt,
                    self._max_attempts,
                    delay,
                )
                await asyncio.sleep(delay)
                continue
            if not 200 <= response.status_code < 300:
                raise ExternalServiceError(
                    f"LLM returned HTTP {response.status_code}",
                    details={"url": url, "body": response.text},
                )
            data = self._parsed(response, url)
            content = _content_of(data)
            prompt_tokens, completion_tokens = _tokens_of(
                data, len(system_prompt) + len(user_message), len(content)
            )
            if budget is not None and budget.meter is not None:
                budget.meter.add(prompt_tokens + completion_tokens)
            if self._ledger is not None:
                await self._ledger.add(
                    self._model,
                    prompt_tokens,
                    completion_tokens,
                    round((time.monotonic() - started) * 1000),
                )
            if not content.strip():
                raise ExternalServiceError(
                    "LLM returned no completion content",
                    details={"url": url, "model": self._model},
                )
            return content
        raise ExternalServiceError(f"LLM request failed: {url}")

    async def _post(self, url: str, **options: Any) -> httpx.Response:
        """One attempt; one that failed is an event (an answered one: the ledger)."""
        async with self._semaphore:
            started = time.monotonic()
            error: str | None = None
            try:
                response = await self._http_client.request("POST", url, **options)
                if not response.is_success:
                    error = f"HTTP {response.status_code}"
                return response
            except (httpx.TimeoutException, httpx.RequestError) as failure:
                error = type(failure).__name__
                raise
            finally:
                if error is not None:
                    record(
                        "llm_call",
                        model=self._model,
                        error=error,
                        duration_ms=round((time.monotonic() - started) * 1000),
                    )

    @staticmethod
    def _parsed(response: httpx.Response, url: str) -> dict[str, Any]:
        """The body of the answer."""
        try:
            data: Any = response.json()
        except ValueError as error:
            raise ExternalServiceError(
                "LLM returned an invalid JSON response",
                details={"url": url, "status_code": response.status_code},
            ) from error
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _backoff(attempt: int) -> float:
        """Return an exponential backoff delay capped at 8 seconds."""
        return float(min(2**attempt, 8))


def _content_of(data: Mapping[str, Any]) -> str:
    """The assistant's text; empty when the answer has none."""
    choices = data.get("choices")
    first = choices[0] if isinstance(choices, list) and choices else None
    message = first.get("message") if isinstance(first, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    return content if isinstance(content, str) else ""


def _tokens_of(data: Mapping[str, Any], sent: int, received: int) -> tuple[int, int]:
    """Tokens in and out as the server counted them.

    Not every server does: then about four characters make a token.
    """
    usage = data.get("usage")
    if not isinstance(usage, dict):
        usage = {}
    prompt, completion = usage.get("prompt_tokens"), usage.get("completion_tokens")
    if isinstance(prompt, int) and isinstance(completion, int):
        return prompt, completion
    total = usage.get("total_tokens")
    if isinstance(total, int):
        prompt = min(sent // 4, total)
        return prompt, total - prompt
    return sent // 4, received // 4
