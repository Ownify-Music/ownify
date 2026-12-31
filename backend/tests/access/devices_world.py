"""Devices over a real database, with a clock and a bot that are not real."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from tests.notification_contract import check_payload

from app.access.devices import Devices
from app.access.people import People
from app.core.task_manager import TaskManager


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 31, 12, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **time: float) -> None:
        self.now += timedelta(**time)


class Bot:
    """Collects the messages, checked against their contract."""

    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []

    async def notify(self, **message: Any) -> bool:
        check_payload(message["notification_type"], message["payload"])
        self.messages.append(message)
        return True


class World:
    def __init__(self, factory: Any, people: People, idle_days: int = 90) -> None:
        self.clock, self.bot, self.tasks = Clock(), Bot(), TaskManager()
        self.people = people
        self.devices = Devices(
            factory,
            people,
            idle_days,
            self.bot,  # type: ignore[arg-type]
            self.tasks,
            clock=self.clock,
        )

    async def token(self, user: int, name: str = "Firefox on Linux") -> str:
        code = await self.devices.new_code(user)
        made = await self.devices.sign_in(code.code, name, "browser", "192.0.2.1")
        return made.token

    async def user_of(self, token: str) -> int | None:
        session = await self.devices.session_of(token, None)
        return session.telegram_user_id if session else None
