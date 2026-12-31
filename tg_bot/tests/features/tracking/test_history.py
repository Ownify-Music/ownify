"""`/history`: pages, search, and the query kept in the message."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.filters import CommandObject
from aiogram.types import Message, MessageEntity
from tests.contract import check_response

from app.features.tracking.handlers import on_history, on_history_page, query_of


class _Backend:
    def __init__(self, total: int) -> None:
        self.total = total
        self.calls: list[tuple[int, str | None]] = []

    async def list_requests(
        self, _user: int, limit: int, offset: int, query: str | None = None
    ) -> dict[str, Any]:
        self.calls.append((offset, query))
        shown = max(0, min(limit, self.total - offset))
        item = {"request_id": "a" * 32, "status": "failed", "artist_name": "Кино"}
        return check_response(
            "GET", "/api/v1/requests", {"items": [item] * shown, "total": self.total}
        )


async def _command(backend: _Backend, args: str | None = None) -> tuple[str, Any]:
    message = SimpleNamespace(from_user=SimpleNamespace(id=7), answer=AsyncMock())
    command = CommandObject(command="history", args=args)
    await on_history(message, command, backend)  # type: ignore[arg-type]
    call = message.answer.await_args
    return call.args[0], call.kwargs["reply_markup"]


def _buttons(markup: Any) -> list[tuple[str, str]]:
    return [(b.text, b.callback_data) for row in markup.inline_keyboard for b in row]


def _message(text: str, *entities: MessageEntity) -> Any:
    message = MagicMock(spec=Message)
    message.text, message.entities = text, list(entities)
    message.edit_text = AsyncMock()
    return message


async def test_one_page_has_no_pager() -> None:
    text, markup = await _command(_Backend(2))
    assert text == "❌ Кино\n❌ Кино"
    assert markup is None


async def test_an_empty_history_and_an_empty_search() -> None:
    assert (await _command(_Backend(0)))[0] == "📭 You have no requests yet."
    text, _ = await _command(_Backend(0), "no such band")
    assert text == "🔎 <code>no such band</code>\n\nNothing found."


async def test_the_search_goes_to_the_backend_and_into_the_message() -> None:
    backend = _Backend(25)
    text, markup = await _command(backend, "  кино   группа ")
    assert backend.calls == [(0, "кино группа")]
    assert text.startswith("🔎 <code>кино группа</code>\n\n❌")
    assert text.endswith("\n\nPage 1 of 3")
    assert _buttons(markup) == [("›", "hist:p2")]


async def test_a_turned_page_reads_the_words_from_the_message() -> None:
    backend = _Backend(25)
    # the emoji takes two UTF-16 units
    entity = MessageEntity(type="code", offset=3, length=4)
    message = _message("🔎 кино\n\n…", entity)
    callback = SimpleNamespace(
        data="hist:p2",
        message=message,
        from_user=SimpleNamespace(id=7),
        answer=AsyncMock(),
    )

    await on_history_page(callback, backend)  # type: ignore[arg-type]

    assert backend.calls == [(10, "кино")]
    assert _buttons(message.edit_text.await_args.kwargs["reply_markup"]) == [
        ("‹", "hist:p1"),
        ("›", "hist:p3"),
    ]


def test_a_message_without_a_search_has_no_words() -> None:
    assert query_of(_message("❌ Кино")) == ""


@pytest.mark.parametrize("data", ["hist:", "hist:p0", "hist:2", "hist:px"])
async def test_a_malformed_page_is_refused(data: str) -> None:
    callback = SimpleNamespace(data=data, message=_message("x"), answer=AsyncMock())
    await on_history_page(callback, _Backend(1))  # type: ignore[arg-type]
    callback.answer.assert_awaited_once_with("Invalid selection", show_alert=True)
