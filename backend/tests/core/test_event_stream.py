"""What the open streams are told, and when they end."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest

from app.core.event_stream import (
    EVENTS,
    MAX_STREAMS,
    MAX_WAITING,
    EventHub,
    StreamEndedError,
)
from app.db.request_changes import RequestChange

ADMIN, OWNER, OTHER = 1, 2, 3
REQUEST = "0123456789abcdef0123456789abcdef"


class _People:
    def is_admin(self, telegram_user_id: int) -> bool:
        return telegram_user_id == ADMIN


class _Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> _Clock:
    return _Clock()


@pytest.fixture
def hub(clock: _Clock) -> EventHub:
    return EventHub(_People(), ["asking"], clock)  # type: ignore[arg-type]


async def _told(stream: Any) -> list[tuple[str, dict[str, Any]]]:
    """Everything that waits on this stream."""
    found = []
    while True:
        try:
            event = await stream.next(0)
        except StreamEndedError:
            return [*found, ("end", {})]
        if event is None:
            return found
        name, data = event.encode().decode().strip().split("\n")
        found.append((name[7:], json.loads(data[6:])))
        # exactly what clients are promised
        assert set(found[-1][1]) == set(EVENTS[found[-1][0]])


async def test_a_change_goes_to_the_owner_and_the_administrators(hub: EventHub) -> None:
    streams = [hub.open(user) for user in (ADMIN, OWNER, OTHER)]
    hub.request_changed(RequestChange(REQUEST, OWNER, "asking", "list"))
    admin, owner, other = [await _told(stream) for stream in streams]
    data = {"id": REQUEST, "parent_id": "list", "status": "asking", "progress": None}
    assert admin == [("request", {**data, "own": False})]
    assert owner == [
        ("request", {**data, "own": True}),
        ("question", {"request_id": REQUEST}),
    ]
    assert other == []


async def test_progress_comes_once_a_second(hub: EventHub, clock: _Clock) -> None:
    stream = hub.open(OWNER)
    for percent in (10, 20):
        hub.message_sent(OWNER, REQUEST, {"percent": percent})
    hub.message_sent(OWNER, "device:1", {})
    clock.now = 1.0
    hub.message_sent(OWNER, REQUEST, {"percent": 30})
    assert [data["progress"] for _name, data in await _told(stream)] == [10, 30]


async def test_a_job_always_tells_its_end(hub: EventHub) -> None:
    stream = hub.open(OWNER)
    for state in ("running", "running", "done"):
        hub.job_changed(OWNER, "j", state)
    assert [data["state"] for _name, data in await _told(stream)] == ["running", "done"]


async def test_settings_of_one_and_of_all(hub: EventHub) -> None:
    owner, other = hub.open(OWNER), hub.open(OTHER)
    hub.settings_changed(OWNER)
    assert await _told(other) == []
    hub.settings_changed()
    hub.library_changed()
    hub.library_changed()
    # what waits already is not told twice
    assert [name for name, _data in await _told(owner)] == ["settings", "library"]
    assert [name for name, _data in await _told(other)] == ["settings", "library"]


async def test_the_oldest_stream_gives_way(hub: EventHub) -> None:
    streams = [hub.open(OWNER) for _ in range(MAX_STREAMS + 1)]
    assert await _told(streams[0]) == [("replaced", {}), ("end", {})]
    assert await _told(streams[1]) == []


async def test_a_stream_that_takes_nothing_is_ended(hub: EventHub) -> None:
    stream, reader = hub.open(OWNER), hub.open(OWNER)
    for number in range(MAX_WAITING + 1):
        hub.job_changed(OWNER, str(number), "done")
        await reader.next(0)
    assert await _told(stream) == [("end", {})]
    assert await _told(reader) == []


async def test_ends_wake_the_streams(hub: EventHub) -> None:
    phone, laptop = hub.open(OWNER, "phone"), hub.open(OWNER, "laptop")
    other = hub.open(OTHER)
    waits = asyncio.create_task(phone.next(60))
    await asyncio.sleep(0)
    hub.end_device("phone")
    with pytest.raises(StreamEndedError):
        await waits
    assert await _told(laptop) == []
    hub.end_person(OWNER)
    assert await _told(laptop) == [("end", {})]
    hub.close()
    assert await _told(other) == [("end", {})]
    assert await _told(hub.open(OTHER)) == [("end", {})]
