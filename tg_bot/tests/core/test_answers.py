"""What a handler answers when its work does not come to its end."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
from tests.refusals import NO_REQUEST, NO_REQUEST_TEXT, NOT_EDITABLE

from app.core.answers import alerted, explained, quietly
from app.core.messages import alert_something_wrong, msg_unexpected_error


@pytest.mark.parametrize(
    ("error", "text"),
    [(NO_REQUEST, NO_REQUEST_TEXT), (KeyError("x"), msg_unexpected_error())],
)
async def test_a_command_is_told_why(error: Exception, text: str) -> None:
    message: Any = SimpleNamespace(answer=AsyncMock())
    async with explained(message):
        raise error
    message.answer.assert_awaited_once_with(text)


@pytest.mark.parametrize(
    ("error", "text"),
    [(NO_REQUEST, NO_REQUEST_TEXT), (KeyError("x"), alert_something_wrong())],
)
async def test_a_tap_is_told_why_even_when_it_is_late(
    error: Exception, text: str
) -> None:
    callback: Any = SimpleNamespace(answer=AsyncMock(side_effect=NOT_EDITABLE))
    async with alerted(callback):
        raise error
    callback.answer.assert_awaited_once_with(text, show_alert=True)


async def test_nothing_is_added_to_work_that_is_done() -> None:
    target: Any = SimpleNamespace(answer=AsyncMock())
    async with explained(target), alerted(target):
        pass
    target.answer.assert_not_awaited()


@pytest.mark.parametrize("error", [None, NOT_EDITABLE, RuntimeError("x")])
async def test_an_edit_may_fail(error: Exception | None) -> None:
    edit = AsyncMock(side_effect=error)
    await quietly(edit, "text", reply_markup=None)
    edit.assert_awaited_once_with("text", reply_markup=None)
