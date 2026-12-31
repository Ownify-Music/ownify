"""The stream of events: who may open it, and what ends it."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from tests.access.devices_world import World
from tests.api.tma_world import ALLOWED_ID, DbEnv, auth_headers

from app.access.people import People
from app.api.v1 import events
from app.config import get_settings
from app.core.event_stream import EventHub
from app.core.problems import register_problem_handlers

URL = "/api/v1/tma/events"


@pytest.fixture
async def world(db_env: DbEnv) -> AsyncIterator[World]:
    register_problem_handlers(db_env.app)
    people = People(get_settings(), db_env.factory)
    world = World(db_env.factory, people)
    db_env.app.state.people = people
    db_env.app.state.devices = world.devices
    db_env.app.state.event_hub = EventHub(people)
    world.devices.on_ended = db_env.app.state.event_hub.end_device
    yield world
    await world.tasks.shutdown()


async def _streaming(env: DbEnv, headers: dict[str, str]) -> asyncio.Task[Any]:
    """A stream being read; the test client gives its text once it ended."""
    reading = asyncio.create_task(env.client.get(URL, headers=headers))
    async with asyncio.timeout(5):
        while not env.app.state.event_hub._streams:
            await asyncio.sleep(0.01)
    return reading


async def _text(reading: asyncio.Task[httpx.Response]) -> str:
    async with asyncio.timeout(5):
        answer = await reading
    assert answer.headers["content-type"].startswith("text/event-stream")
    assert answer.headers["cache-control"] == "no-store"
    return answer.text


async def test_nobody_unknown(db_env: DbEnv, world: World) -> None:
    assert (await db_env.client.get(URL)).status_code == 401


async def test_events_until_the_backend_stops(db_env: DbEnv, world: World) -> None:
    reading = await _streaming(db_env, auth_headers())
    db_env.app.state.event_hub.library_changed()
    db_env.app.state.event_hub.close()
    assert await _text(reading) == ":\n\nevent: library\ndata: {}\n\n"


async def test_signing_out_ends_the_stream(db_env: DbEnv, world: World) -> None:
    token = await world.token(ALLOWED_ID)
    reading = await _streaming(db_env, {"Authorization": f"Bearer {token}"})
    [device] = await world.devices.all_of(ALLOWED_ID)
    await world.devices.end(device.id, ALLOWED_ID)
    assert await _text(reading) == ":\n\n"


async def test_a_session_that_ran_out_is_noticed(
    db_env: DbEnv, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(events, "HEARTBEAT_SECONDS", 0.05)
    monkeypatch.setattr(events, "CHECK_SECONDS", 0.2)
    token = await world.token(ALLOWED_ID)
    reading = await _streaming(db_env, {"Authorization": f"Bearer {token}"})
    await asyncio.sleep(0.4)
    assert not reading.done()
    world.clock.advance(days=100)
    text = await _text(reading)
    assert text.count(":\n\n") > 2
    assert db_env.app.state.event_hub._streams == []
