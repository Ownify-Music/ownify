"""The MusicBrainz client: contact, limiter with two priorities, retries."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from app.core.errors import ExternalServiceError
from app.core.musicbrainz_client import (
    DEFAULT_CONTACT,
    PROCESS_LIMITER,
    MusicBrainzClient,
    RequestLimiter,
    quote,
)


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.slept.append(round(seconds, 3))
        self.now += seconds
        await asyncio.sleep(0)


def _client(handler, clock: _Clock | None = None, contact: str = ""):
    clock = clock or _Clock()
    return MusicBrainzClient(
        httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        contact,
        limiter=RequestLimiter(1.0, clock=clock, sleep=clock.sleep),
        base_url="https://mb.test/ws/2",
        sleep=clock.sleep,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("contact", "sent"), [(" me@example.org ", "me@example.org"), ("", DEFAULT_CONTACT)]
)
async def test_every_request_names_a_contact(contact: str, sent: str) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"id": "x"})

    assert await _client(handler, contact=contact).get("/artist/x", {}) == {"id": "x"}
    assert seen[0].headers["User-Agent"] == f"Ownify/1.0 ( {sent} )"
    assert seen[0].url.params["fmt"] == "json"


@pytest.mark.asyncio
async def test_one_request_per_interval() -> None:
    clock = _Clock()
    client = _client(lambda _r: httpx.Response(200, json={}), clock)
    for _ in range(3):
        await client.get("/x", {})
    assert clock.slept == [1.0, 1.0]
    assert PROCESS_LIMITER._interval == 1.1


@pytest.mark.asyncio
async def test_a_waiting_person_goes_before_background_work() -> None:
    clock = _Clock()
    limiter = RequestLimiter(1.0, clock=clock, sleep=clock.sleep)
    order: list[str] = []

    async def call(name: str, background: bool) -> None:
        await limiter.wait(background=background)
        order.append(name)

    await limiter.wait()
    tasks = [
        asyncio.create_task(call(name, name.startswith("b")))
        for name in ("b1", "b2", "b3", "person")
    ]
    await asyncio.gather(*tasks)
    assert order == ["b1", "person", "b2", "b3"]


@pytest.mark.asyncio
async def test_a_cancelled_caller_does_not_block_the_others() -> None:
    clock = _Clock()
    limiter = RequestLimiter(1.0, clock=clock, sleep=clock.sleep)
    tasks = [asyncio.create_task(limiter.wait()) for _ in range(3)]
    await asyncio.sleep(0)
    tasks[1].cancel()
    await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), 1)
    assert tasks[1].cancelled() and tasks[2].exception() is None
    await asyncio.wait_for(limiter.wait(), 1)


@pytest.mark.asyncio
async def test_busy_and_broken_answers_are_retried() -> None:
    clock = _Clock()
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectError("reset", request=request)
        if calls == 2:
            return httpx.Response(503, headers={"Retry-After": "120"})
        return httpx.Response(200, json={"ok": 1})

    assert await _client(handler, clock).get("/x", {}) == {"ok": 1}
    # the pause after the broken connection covers the limiter's interval
    assert clock.slept == [1.0, 10.0]


@pytest.mark.asyncio
async def test_three_failures_are_an_error_and_404_is_nothing() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(404 if request.url.path.endswith("gone") else 503)

    client = _client(handler)
    with pytest.raises(ExternalServiceError, match="HTTP 503"):
        await client.get("/x", {})
    assert calls == 3
    assert await client.get("/gone", {}) == {}


@pytest.mark.asyncio
async def test_a_page_instead_of_json_is_an_error() -> None:
    client = _client(lambda _r: httpx.Response(200, text="<html>"))
    with pytest.raises(ExternalServiceError, match="JSON"):
        await client.get("/x", {})


def test_search_phrases_are_escaped() -> None:
    assert quote('AC/DC "live"') == '"AC\\/DC \\"live\\""'
