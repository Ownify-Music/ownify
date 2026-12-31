"""Unit tests for the allowlist auth middleware (incl. inline queries)."""

from datetime import datetime
from typing import Any

import pytest
from aiogram.types import Chat, InlineQuery, Message, Update, User

from app.core.access import AccessList
from app.core.middlewares.auth import AuthMiddleware

ALLOWED_ID = 123
STRANGER_ID = 999


class FakeBot:
    """Bot double recording answer_inline_query calls."""

    def __init__(self, exc: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self.exc = exc

    async def answer_inline_query(self, inline_query_id: str, **kwargs: Any) -> None:
        self.calls.append({"inline_query_id": inline_query_id, **kwargs})
        if self.exc is not None:
            raise self.exc


def _user(user_id: int) -> User:
    return User(id=user_id, is_bot=False, first_name="Test")


def _inline_query(user_id: int, query: str = "radiohead") -> InlineQuery:
    return InlineQuery(
        id="iq1",
        from_user=_user(user_id),
        query=query,
        offset="",
    )


def _message(user_id: int) -> Message:
    return Message(
        message_id=1,
        date=datetime.now(),
        chat=Chat(id=user_id, type="private"),
        from_user=_user(user_id),
    )


async def _pass_handler(event: Any, data: dict[str, Any]) -> str:
    return "passed"


async def _run(
    middleware: AuthMiddleware,
    event: Any,
    data: dict[str, Any] | None = None,
) -> Any:
    return await middleware(_pass_handler, event, data or {})


# ------------------------------------------------------------------ messages


@pytest.mark.asyncio
async def test_allowed_user_passes_through() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    assert await _run(middleware, _message(ALLOWED_ID)) == "passed"


@pytest.mark.asyncio
async def test_stranger_message_dropped_without_answer() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    bot = FakeBot()
    result = await _run(middleware, _message(STRANGER_ID), {"bot": bot})
    assert result is None
    assert bot.calls == []


@pytest.mark.asyncio
async def test_empty_allowlist_ignores_everyone() -> None:
    middleware = AuthMiddleware(AccessList([]))
    bot = FakeBot()
    assert await _run(middleware, _message(ALLOWED_ID), {"bot": bot}) is None
    assert await _run(middleware, _message(STRANGER_ID), {"bot": bot}) is None
    assert bot.calls == []


# ------------------------------------------------------------- inline queries


@pytest.mark.asyncio
async def test_stranger_inline_query_answered_empty_and_dropped() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    bot = FakeBot()
    query = _inline_query(STRANGER_ID)
    result = await _run(middleware, query, {"bot": bot})
    assert result is None
    assert bot.calls == [{"inline_query_id": "iq1", "results": [], "is_personal": True}]


@pytest.mark.asyncio
async def test_allowed_user_inline_query_passes_through() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    bot = FakeBot()
    result = await _run(middleware, _inline_query(ALLOWED_ID), {"bot": bot})
    assert result == "passed"
    assert bot.calls == []


@pytest.mark.asyncio
async def test_stranger_inline_query_without_bot_is_dropped() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    result = await _run(middleware, _inline_query(STRANGER_ID), {})
    assert result is None


@pytest.mark.asyncio
async def test_stranger_inline_query_answer_failure_is_swallowed() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    bot = FakeBot(exc=RuntimeError("telegram down"))
    result = await _run(middleware, _inline_query(STRANGER_ID), {"bot": bot})
    assert result is None
    assert len(bot.calls) == 1


@pytest.mark.asyncio
async def test_stranger_inline_query_via_update_wrapper() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    bot = FakeBot()
    update = Update(update_id=1, inline_query=_inline_query(STRANGER_ID))
    result = await _run(middleware, update, {"bot": bot})
    assert result is None
    assert bot.calls == [{"inline_query_id": "iq1", "results": [], "is_personal": True}]


# --------------------------------------------------------- handler signature


@pytest.mark.asyncio
async def test_handler_receives_data_dict() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    captured: dict[str, Any] = {}

    async def handler(event: Any, data: dict[str, Any]) -> None:
        captured.update(data)

    await middleware(handler, _message(ALLOWED_ID), {"backend": "client"})
    assert captured == {"backend": "client"}


@pytest.mark.asyncio
async def test_event_without_user_is_dropped() -> None:
    middleware = AuthMiddleware(AccessList([ALLOWED_ID]))
    event = Update(update_id=2)
    assert await _run(middleware, event) is None


def test_empty_allowlist_is_logged_at_startup(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level("WARNING"):
        AuthMiddleware(AccessList([]))
    assert "TELEGRAM_ALLOWED_USER_IDS is empty" in caplog.text
