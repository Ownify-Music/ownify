"""Events reach the containers that want them and delay nobody."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from tests.remote.remote_fake import manifest
from tests.remote.world import MUSIC, World

from app.core.task_manager import TaskManager
from app.db import repository
from app.db.statuses import STATUS_IMPORTING
from app.lyrics.lyrics_service import LyricsService
from app.pipeline.request_pipeline import RequestPipeline
from app.remote import events as events_module
from app.remote.events import EventSender


@pytest.fixture(autouse=True)
def _no_pauses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(events_module, "ATTEMPTS", (0.0, 0.0, 0.0))


@pytest.fixture
def tasks() -> TaskManager:
    return TaskManager()


def _sender(world: World, tasks: TaskManager) -> EventSender:
    return EventSender(
        world.factory, world.directory, world.fake.client(), tasks, MUSIC
    )


async def _done(tasks: TaskManager) -> None:
    async with asyncio.timeout(5):
        await asyncio.gather(*tasks._tasks.values())


async def test_an_import_is_told_with_its_files(
    world: World, tasks: TaskManager
) -> None:
    request_id = await world.request()

    await _sender(world, tasks).imported(request_id)
    await _done(tasks)

    (event,) = world.fake.bodies("/events")
    assert event["type"] == "track.imported"
    assert event["data"]["request_id"] == request_id
    assert [track["path"] for track in event["data"]["tracks"]] == [
        "Kino/Night/01.flac",
        "Kino/Night/02.flac",
    ]


async def test_an_event_nobody_wants_is_not_sent(
    world: World, tasks: TaskManager
) -> None:
    await _sender(world, tasks).lyrics_written(await world.request())

    assert tasks._tasks == {}


async def test_three_attempts_then_a_warning(
    world: World, tasks: TaskManager, caplog: Any
) -> None:
    world.fake.lenient = True
    world.fake.on("/events", 503)

    await _sender(world, tasks).imported(await world.request())
    await _done(tasks)

    assert len(world.fake.bodies("/events")) == 3
    assert "missed track.imported" in caplog.text


async def test_the_second_attempt_carries_the_same_event(
    world: World, tasks: TaskManager
) -> None:
    world.fake.lenient = True
    answers = iter([(500, None), (204, None)])
    world.fake.routes["/events"] = lambda _body: next(answers)

    await _sender(world, tasks).imported(await world.request())
    await _done(tasks)

    first, second = world.fake.bodies("/events")
    assert first["id"] == second["id"]


async def test_an_import_does_not_wait_for_a_silent_container(
    world: World, tasks: TaskManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _never(*_args: Any) -> None:
        await asyncio.Event().wait()

    sender = _sender(world, tasks)
    monkeypatch.setattr(sender._client, "send", _never)
    request_id = await world.request()
    async with world.factory() as session:
        await repository.update_request_status(session, request_id, STATUS_IMPORTING)

    async with asyncio.timeout(5):
        done = await RequestPipeline(world.factory, events=sender).finish_import(
            request_id, [], "Kino", "Night"
        )

    assert done
    await asyncio.sleep(0.05)
    await tasks.shutdown()


async def test_a_lyrics_run_is_told_with_the_state_of_the_lyrics(
    world: World, tasks: TaskManager
) -> None:
    world.fake.manifest = manifest(events=["lyrics.written"])
    await world.restart()
    request_id = await world.request()
    async with world.factory() as session:
        await repository.update_request_status(session, request_id, STATUS_IMPORTING)

    service = LyricsService(
        session_factory=world.factory,
        lyrics_provider=_NoLyrics(),  # type: ignore[arg-type]
        translator=None,  # type: ignore[arg-type]
        translation_enabled=False,
        events=_sender(world, tasks),
    )
    await service.process_album_lyrics(request_id)
    await _done(tasks)

    (event,) = world.fake.bodies("/events")
    assert event["type"] == "lyrics.written"
    assert {track["lyrics"] for track in event["data"]["tracks"]} == {"not_found"}


class _NoLyrics:
    async def get_best(self, *_args: Any, **_kwargs: Any) -> None:
        return None
