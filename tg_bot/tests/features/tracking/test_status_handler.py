"""Tests for the `/status` handler: the acting user reaches every lookup."""

from types import SimpleNamespace
from typing import Any

import pytest
from aiogram.filters import CommandObject
from tests.contract import check_response
from tests.refusals import NOT_YOURS, NOT_YOURS_TEXT

from app.features.tracking.handlers import on_status
from app.features.tracking.messages import msg_request_detail, msg_status_usage

REQUEST_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"
USER_ID = 123
DETAIL: dict[str, Any] = check_response(
    "GET",
    f"/api/v1/requests/{REQUEST_ID}",
    {
        "request_id": REQUEST_ID,
        "status": "completed",
        "artist_name": "Radiohead",
        "album_name": "OK Computer",
        "tracks": [],
    },
)


class FakeMessage:
    """Minimal message double recording replies."""

    def __init__(self, user_id: int = USER_ID) -> None:
        self.from_user = SimpleNamespace(id=user_id)
        self.answers: list[str] = []

    async def answer(self, text: str, reply_markup: Any = None) -> None:
        self.answers.append(text)


class StubBackendClient:
    """Backend double recording the detail lookups it receives."""

    def __init__(self, exc: Exception | None = None) -> None:
        self.exc = exc
        self.detail_calls: list[tuple[str, int]] = []

    async def get_request(
        self, request_id: str, *, telegram_user_id: int
    ) -> dict[str, Any]:
        self.detail_calls.append((request_id, telegram_user_id))
        if self.exc is not None:
            raise self.exc
        return DETAIL

    async def list_requests(
        self,
        telegram_user_id: int,
        limit: int = 10,
        offset: int = 0,
        query: str | None = None,
    ) -> dict[str, Any]:
        return check_response(
            "GET",
            "/api/v1/requests",
            {"items": [{"request_id": REQUEST_ID}], "total": 1},
        )


async def _run(args: str, backend: StubBackendClient) -> FakeMessage:
    message = FakeMessage()
    command = CommandObject(prefix="/", command="status", args=args or None)
    await on_status(message, command, backend)  # type: ignore[arg-type]
    return message


@pytest.mark.asyncio
async def test_status_by_id_sends_the_acting_user() -> None:
    backend = StubBackendClient()
    message = await _run(REQUEST_ID, backend)
    assert backend.detail_calls == [(REQUEST_ID, USER_ID)]
    assert message.answers == [msg_request_detail(DETAIL)]


@pytest.mark.asyncio
async def test_status_latest_sends_the_acting_user() -> None:
    backend = StubBackendClient()
    message = await _run("", backend)
    assert backend.detail_calls == [(REQUEST_ID, USER_ID)]
    assert message.answers == [msg_request_detail(DETAIL)]


@pytest.mark.asyncio
async def test_status_of_another_users_request_is_refused() -> None:
    backend = StubBackendClient(exc=NOT_YOURS)
    message = await _run(REQUEST_ID, backend)
    assert message.answers == [NOT_YOURS_TEXT]


@pytest.mark.parametrize(
    "bad_id",
    ["../search?q=x", "abc", REQUEST_ID + "0", REQUEST_ID[:-1] + "z", "../../health"],
)
@pytest.mark.asyncio
async def test_status_with_a_malformed_id_shows_usage_and_calls_nothing(
    bad_id: str,
) -> None:
    backend = StubBackendClient()

    message = await _run(bad_id, backend)

    assert backend.detail_calls == []
    assert message.answers == [msg_status_usage()]


@pytest.mark.asyncio
async def test_status_accepts_an_upper_case_id() -> None:
    backend = StubBackendClient()

    await _run(REQUEST_ID.upper(), backend)

    assert backend.detail_calls == [(REQUEST_ID.upper(), USER_ID)]
