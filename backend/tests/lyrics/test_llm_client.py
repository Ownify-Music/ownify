"""Unit tests for the OpenAI-compatible LLM client."""

from __future__ import annotations

import asyncio
import json
from datetime import date
from typing import Any

import httpx
import pytest

from app.access.limits import TokenMeter
from app.core.errors import ExternalServiceError
from app.lyrics.llm_client import (
    LlmBudget,
    LlmCallLimitError,
    LlmClient,
    TokenLimitError,
)

_COMPLETION_JSON = {
    "id": "chatcmpl-1",
    "object": "chat.completion",
    "model": "test-model",
    "choices": [
        {"index": 0, "message": {"role": "assistant", "content": "переведённый текст"}}
    ],
    "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
}


def make_client(
    handler: Any, max_retries: int = 2
) -> tuple[LlmClient, httpx.AsyncClient]:
    """Build an LlmClient backed by a mocked transport."""
    http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = LlmClient(
        base_url="https://llm.test/v1",
        api_key="sk-test",
        model="test-model",
        http_client=http_client,
        max_retries=max_retries,
    )
    return client, http_client


@pytest.fixture()
def fast_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Replace ``asyncio.sleep`` with an instant no-op that records delays."""
    slept: list[float] = []
    original_sleep = asyncio.sleep

    async def _fast_sleep(delay: float) -> None:
        slept.append(delay)
        await original_sleep(0)

    monkeypatch.setattr(asyncio, "sleep", _fast_sleep)
    return slept


@pytest.mark.asyncio
async def test_chat_completion_posts_expected_payload() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["authorization"] = request.headers["Authorization"]
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json=_COMPLETION_JSON)

    client, http_client = make_client(handler)
    try:
        result = await client.chat_completion(
            "system prompt",
            "user message",
            temperature=0.3,
            max_tokens=520,
            timeout=7.5,
        )
    finally:
        await http_client.aclose()

    assert result == "переведённый текст"
    assert captured["path"] == "/v1/chat/completions"
    assert captured["authorization"] == "Bearer sk-test"
    body = captured["body"]
    assert body["model"] == "test-model"
    assert body["temperature"] == pytest.approx(0.3)
    assert body["max_tokens"] == 520
    assert body["messages"] == [
        {"role": "system", "content": "system prompt"},
        {"role": "user", "content": "user message"},
    ]


@pytest.mark.asyncio
async def test_transient_500_retries_then_succeeds(fast_sleep: list[float]) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) < 3:
            return httpx.Response(503, text="overloaded")
        return httpx.Response(200, json=_COMPLETION_JSON)

    client, http_client = make_client(handler)
    try:
        result = await client.chat_completion("s", "u")
    finally:
        await http_client.aclose()

    assert result == "переведённый текст"
    assert len(calls) == 3
    assert fast_sleep == [2.0, 4.0]


@pytest.mark.asyncio
async def test_rate_limit_429_retries_then_succeeds(fast_sleep: list[float]) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, text="slow down")
        return httpx.Response(200, json=_COMPLETION_JSON)

    client, http_client = make_client(handler)
    try:
        result = await client.chat_completion("s", "u")
    finally:
        await http_client.aclose()

    assert result == "переведённый текст"
    assert len(calls) == 2
    assert fast_sleep == [2.0]


@pytest.mark.asyncio
async def test_persistent_500_raises_external_service_error(
    fast_sleep: list[float],
) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500, text="boom")

    client, http_client = make_client(handler)
    try:
        with pytest.raises(ExternalServiceError, match="HTTP 500 after 3 attempts"):
            await client.chat_completion("s", "u")
    finally:
        await http_client.aclose()

    assert len(calls) == 3
    assert fast_sleep == [2.0, 4.0]


@pytest.mark.asyncio
async def test_connect_errors_raise_after_exhaustion(fast_sleep: list[float]) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectError("connection refused", request=request)

    client, http_client = make_client(handler)
    try:
        with pytest.raises(ExternalServiceError, match="failed after 3 attempts"):
            await client.chat_completion("s", "u")
    finally:
        await http_client.aclose()

    assert len(calls) == 3


@pytest.mark.asyncio
async def test_unauthorized_fails_fast_without_retry() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(401, text="bad key")

    client, http_client = make_client(handler)
    try:
        with pytest.raises(ExternalServiceError, match="HTTP 401"):
            await client.chat_completion("s", "u")
    finally:
        await http_client.aclose()

    assert calls == [1]


@pytest.mark.asyncio
async def test_invalid_json_raises_external_service_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>not json</html>")

    client, http_client = make_client(handler)
    try:
        with pytest.raises(ExternalServiceError, match="invalid JSON"):
            await client.chat_completion("s", "u")
    finally:
        await http_client.aclose()


@pytest.mark.asyncio
async def test_empty_choices_raise_external_service_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": []})

    client, http_client = make_client(handler)
    try:
        with pytest.raises(ExternalServiceError, match="no completion content"):
            await client.chat_completion("s", "u")
    finally:
        await http_client.aclose()


@pytest.mark.asyncio
async def test_null_content_raises_external_service_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": None}}]},
        )

    client, http_client = make_client(handler)
    try:
        with pytest.raises(ExternalServiceError, match="no completion content"):
            await client.chat_completion("s", "u")
    finally:
        await http_client.aclose()


# ─── Call budgets and concurrency ────────────────────────────────────────────


def _ok_handler(counter: dict[str, int]) -> Any:
    def handler(request: httpx.Request) -> httpx.Response:
        counter["http"] = counter.get("http", 0) + 1
        return httpx.Response(200, json=_COMPLETION_JSON)

    return handler


@pytest.mark.asyncio
async def test_every_attempt_spends_the_request_budget(fast_sleep: list[float]) -> None:
    """A transport retry costs a call too — the budget counts HTTP requests."""
    statuses = iter([500, 200])

    def handler(request: httpx.Request) -> httpx.Response:
        status = next(statuses)
        if status == 200:
            return httpx.Response(200, json=_COMPLETION_JSON)
        return httpx.Response(status, text="boom")

    client, http_client = make_client(handler)
    budget = LlmBudget(5)
    try:
        await client.chat_completion("sys", "user", budget=budget)
    finally:
        await http_client.aclose()

    assert budget.used == 2


@pytest.mark.asyncio
async def test_budget_running_out_between_retries_stops_the_call(
    fast_sleep: list[float],
) -> None:
    calls = {"http": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["http"] += 1
        return httpx.Response(500, text="boom")

    client, http_client = make_client(handler)
    try:
        with pytest.raises(LlmCallLimitError) as excinfo:
            await client.chat_completion("sys", "user", budget=LlmBudget(1))
    finally:
        await http_client.aclose()

    assert calls["http"] == 1
    assert "budget exhausted" in excinfo.value.message


@pytest.mark.asyncio
async def test_tokens_are_counted_for_the_person() -> None:
    meter = TokenMeter("2026-12-25", 0, lambda: 150)
    budget = LlmBudget(0, meter)
    counter: dict[str, int] = {}
    client, http_client = make_client(_ok_handler(counter))
    try:
        await client.chat_completion("sys", "user", budget=budget)
        assert (meter.used, meter.unsaved_calls) == (150, 1)
        with pytest.raises(TokenLimitError):
            await client.chat_completion("sys", "user", budget=budget)
    finally:
        await http_client.aclose()
    assert budget.used == 1


@pytest.mark.asyncio
async def test_exhausted_budget_sends_nothing() -> None:
    counter: dict[str, int] = {}
    client, http_client = make_client(_ok_handler(counter))
    budget = LlmBudget(1)
    budget.try_take()
    try:
        with pytest.raises(LlmCallLimitError):
            await client.chat_completion("sys", "user", budget=budget)
    finally:
        await http_client.aclose()

    assert counter == {}


@pytest.mark.asyncio
async def test_daily_call_limit_is_shared_and_resets_on_a_new_day() -> None:
    counter: dict[str, int] = {}
    http_client = httpx.AsyncClient(transport=httpx.MockTransport(_ok_handler(counter)))
    client = LlmClient(
        "https://llm.test/v1", "sk", "m", http_client=http_client, daily_call_limit=2
    )
    try:
        await client.chat_completion("sys", "a", budget=LlmBudget(10))
        await client.chat_completion("sys", "b", budget=LlmBudget(10))
        with pytest.raises(LlmCallLimitError) as excinfo:
            await client.chat_completion("sys", "c", budget=LlmBudget(10))
        assert excinfo.value.details == {"limit": "daily"}
        assert client._day_calls == 2

        client._day = date(2000, 1, 1)  # simulate yesterday's counter
        await client.chat_completion("sys", "d")
    finally:
        await http_client.aclose()

    assert counter["http"] == 3
    assert client._day_calls == 1


@pytest.mark.asyncio
async def test_concurrent_requests_are_capped_process_wide() -> None:
    in_flight = {"now": 0, "max": 0}

    class _SlowHttp:
        async def request(self, *args: Any, **kwargs: Any) -> httpx.Response:
            in_flight["now"] += 1
            in_flight["max"] = max(in_flight["max"], in_flight["now"])
            await asyncio.sleep(0.01)
            in_flight["now"] -= 1
            return httpx.Response(200, json=_COMPLETION_JSON)

    client = LlmClient(
        "https://llm.test/v1", "sk", "m", http_client=_SlowHttp(), max_concurrency=2
    )

    await asyncio.gather(*(client.chat_completion("sys", str(i)) for i in range(6)))

    assert in_flight["max"] == 2
