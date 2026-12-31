"""Which messages are sent, sent without a sound, left out or held."""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.notification_contract import check_payload

import app.db.models  # noqa: F401
from app.core.notification_gate import (
    SUMMARY_MESSAGES,
    MorningPost,
    NotificationGate,
    NotificationPreference,
    Way,
    is_quiet,
)
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.base import Base

USER = 42
CARD = {"telegram_chat_id": USER, "telegram_message_id": 7}
Factory = async_sessionmaker[AsyncSession]


@pytest.fixture
async def factory(tmp_path: Any) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'gate.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


class _World:
    """A person's settings, the hour, and what the bot was sent."""

    def __init__(self, factory: Factory) -> None:
        self.factory = factory
        self.values: dict[str, Any] = {}
        self.hour = 12
        self.down = False
        self.sent: list[dict[str, Any]] = []
        self.gate = NotificationGate(
            factory,
            self._values_of,
            "Europe/Berlin",
            preferences=[
                NotificationPreference(
                    "notify_steps", frozenset({"step"}), samples=True
                )
            ],
            questions=["question"],
            clock=lambda: datetime(2026, 1, 5, self.hour - 1, 30, tzinfo=UTC),
        )
        self.post = MorningPost(factory, self.gate, self._deliver, lambda _id: True)

    async def _values_of(self, _user_id: int) -> Mapping[str, Any]:
        return self.values

    async def _deliver(self, **envelope: Any) -> bool:
        if self.down:
            return False
        check_payload(envelope["notification_type"], envelope["payload"])
        self.sent.append(envelope["payload"])
        return True

    async def way(
        self,
        kind: str,
        payload: Mapping[str, Any] | None = None,
        request_id: str = "r1",
        *,
        asked: bool = False,
    ) -> Way:
        return await self.gate.way(USER, kind, request_id, payload or {}, asked=asked)

    async def held(self) -> list[str]:
        async with self.factory() as session:
            rows = await repository.list_held_notifications(session, USER)
        return [row.type for row in rows]


@pytest.fixture
def world(factory: Factory) -> _World:
    return _World(factory)


def test_quiet_hours() -> None:
    assert [is_quiet("23-08", hour) for hour in (22, 23, 0, 7, 8)] == [
        False,
        True,
        True,
        True,
        False,
    ]
    assert [is_quiet("01-06", hour) for hour in (0, 1, 5, 6)] == [
        False,
        True,
        True,
        False,
    ]
    assert not is_quiet("off", 3)


@pytest.mark.asyncio
async def test_everything_is_sent_by_default(world: _World) -> None:
    for kind in ("lyrics_completed", "library_scan_completed", "request_failed"):
        assert await world.way(kind) is Way.SEND


@pytest.mark.asyncio
async def test_a_kind_that_is_switched_off_only_changes_a_card(world: _World) -> None:
    world.values = {"notify_lyrics": False, "notify_scans": False}

    assert await world.way("lyrics_completed") is Way.LEFT_OUT
    assert await world.way("lyrics_completed", CARD) is Way.SEND
    assert await world.way("library_scan_completed") is Way.LEFT_OUT
    assert await world.way("library_scan_completed", asked=True) is Way.SEND
    assert await world.way("request_failed") is Way.SEND


@pytest.mark.asyncio
async def test_samples_need_a_card(world: _World) -> None:
    assert await world.way("step") is Way.LEFT_OUT
    assert await world.way("step", CARD) is Way.SEND

    world.values = {"notify_steps": False}

    assert await world.way("step", CARD) is Way.LEFT_OUT
    assert await world.way("step", {**CARD, "final": True}) is Way.SEND


@pytest.mark.asyncio
async def test_the_night_holds_new_messages_only(world: _World) -> None:
    world.values, world.hour = {"quiet_hours": "23-08"}, 23

    assert await world.way("lyrics_completed", CARD) is Way.SILENT
    assert await world.way("question") is Way.SILENT
    assert await world.way("disk_low", asked=True) is Way.SILENT
    answer = {"reply_to_message_id": 5}
    assert await world.way("extension_job_finished", answer) is Way.SILENT
    assert await world.held() == []

    assert await world.way("lyrics_started") is Way.HELD
    assert await world.way("lyrics_completed") is Way.HELD
    assert await world.way("request_failed", request_id="r2") is Way.HELD
    assert await world.held() == ["lyrics_completed", "request_failed"]


@pytest.mark.asyncio
async def test_a_question_takes_the_place_of_what_was_held(world: _World) -> None:
    world.values, world.hour = {"quiet_hours": "23-08"}, 23
    await world.way("lyrics_started")

    await world.way("question")

    assert await world.held() == []


@pytest.mark.asyncio
async def test_one_summary_comes_in_the_morning(world: _World) -> None:
    world.values, world.hour = {"quiet_hours": "23-08"}, 23
    for number in range(SUMMARY_MESSAGES + 2):
        await world.way("disk_low", {"free_bytes": number}, f"r{number:02}")

    await world.post.send_due()
    assert world.sent == []

    world.hour, world.down = 8, True
    await world.post.send_due()
    assert len(await world.held()) == SUMMARY_MESSAGES + 2

    world.down = False
    await world.post.send_due()
    await world.post.send_due()

    (summary,) = world.sent
    assert summary["more"] == 2
    assert summary["messages"][0] == {"type": "disk_low", "payload": {"free_bytes": 0}}
    assert len(summary["messages"]) == SUMMARY_MESSAGES
    assert await world.held() == []


@pytest.mark.asyncio
async def test_who_lost_access_gets_no_summary(world: _World) -> None:
    world.values, world.hour = {"quiet_hours": "23-08"}, 23
    await world.way("disk_low")
    post = MorningPost(world.factory, world.gate, world._deliver, lambda _id: False)

    await post.send_due()

    assert world.sent == []
    assert await world.held() == []


@pytest.mark.asyncio
async def test_settings_that_cannot_be_read_stop_no_message(factory: Factory) -> None:
    async def broken(_user_id: int) -> Mapping[str, Any]:
        raise RuntimeError

    gate = NotificationGate(factory, broken, "UTC")

    assert await gate.way(USER, "lyrics_completed", "r1", {}) is Way.SEND


@pytest.mark.asyncio
async def test_the_notifier_asks_the_gate(world: _World) -> None:
    posted: list[bytes] = []

    def answer(request: httpx.Request) -> httpx.Response:
        posted.append(request.content)
        return httpx.Response(202)

    async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as client:
        notifier = TgNotifier("http://bot", "secret", client, gate=world.gate)

        async def send(kind: str) -> bool:
            return await notifier.notify(
                telegram_user_id=USER, notification_type=kind, request_id="r1"
            )

        world.values, world.hour = {"quiet_hours": "23-08"}, 23
        assert await send("disk_low")
        assert posted == []
        assert await send("question")
        world.hour = 12
        assert await send("disk_low")

    assert [b'"silent"' in body for body in posted] == [True, False]
