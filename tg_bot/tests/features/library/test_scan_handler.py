"""Tests for the `/scan` handler."""

from types import SimpleNamespace
from typing import Any

import pytest
from tests.contract import check_response
from tests.refusals import refused

from app.core.backend_client import BackendError
from app.features.library.handlers import on_scan
from app.features.library.messages import msg_scan_started

USER_ID = 123


class FakeMessage:
    def __init__(self) -> None:
        self.from_user = SimpleNamespace(id=USER_ID)
        self.answers: list[str] = []

    async def answer(self, text: str, reply_markup: Any = None) -> None:
        self.answers.append(text)


class StubBackendClient:
    def __init__(self, exc: Exception | None = None) -> None:
        self.exc = exc
        self.calls: list[int] = []

    async def start_library_scan(self, telegram_user_id: int) -> dict[str, Any]:
        self.calls.append(telegram_user_id)
        if self.exc is not None:
            raise self.exc
        return check_response("POST", "/api/v1/library/scan", {"started": True})


@pytest.mark.asyncio
async def test_scan_starts_a_scan_for_the_user() -> None:
    message, backend = FakeMessage(), StubBackendClient()

    await on_scan(message, backend)  # type: ignore[arg-type]

    assert backend.calls == [USER_ID]
    assert message.answers == [msg_scan_started()]


@pytest.mark.asyncio
async def test_a_running_scan_is_reported() -> None:
    message = FakeMessage()
    backend = StubBackendClient(refused(409, "already_running", what="scan"))

    await on_scan(message, backend)  # type: ignore[arg-type]

    assert message.answers == [
        "⚠️ A library scan is already running: its report is on the way"
    ]


@pytest.mark.asyncio
async def test_other_backend_errors_are_rendered() -> None:
    message = FakeMessage()

    await on_scan(message, StubBackendClient(BackendError(None, "down")))  # type: ignore[arg-type]

    assert len(message.answers) == 1 and message.answers[0] != msg_scan_started()
