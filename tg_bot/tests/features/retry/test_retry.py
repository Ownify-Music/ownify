"""`[ 🔁 Retry ]`: where it is offered, and what a tap does with the card."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import Message
from tests.contract import check_notification
from tests.refusals import refused

from app.core.callbacks import decode_retry, encode_retry
from app.core.keyboards import build_retry_keyboard
from app.features.retry.handlers import on_retry
from app.internal_api.messages import core_kinds

REQUEST_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"


def _tap(order: list[Any]) -> Any:
    card = MagicMock(spec=Message)
    card.html_text = "❌ <b>Not found</b>"
    card.reply_markup = build_retry_keyboard(REQUEST_ID)
    card.chat = SimpleNamespace(id=10)
    card.message_id = 20

    async def edit(text: str, reply_markup: Any = None) -> None:
        order.append((text, reply_markup))

    card.edit_text = edit
    return SimpleNamespace(
        data=encode_retry(REQUEST_ID),
        message=card,
        from_user=SimpleNamespace(id=7),
        answer=AsyncMock(),
    )


class _Backend:
    def __init__(self, order: list[Any], error: Exception | None = None) -> None:
        self.order, self.error = order, error

    async def retry_request(self, request_id: str, **card: int) -> dict[str, Any]:
        self.order.append((request_id, card))
        if self.error is not None:
            raise self.error
        return {"request_id": "b" * 32, "status": "queued"}


def test_the_codec() -> None:
    assert decode_retry(encode_retry(REQUEST_ID)) == REQUEST_ID
    assert decode_retry("retry:nope") is None
    assert decode_retry(f"tr:{REQUEST_ID}") is None


@pytest.mark.parametrize("can_retry", [True, False])
def test_a_failure_offers_a_retry_when_it_can(can_retry: bool) -> None:
    payload = {"error_code": "unexpected", "can_retry": can_retry}
    check_notification("request_failed", payload)
    keyboard = core_kinds()["request_failed"].keyboard
    assert keyboard is not None
    markup = keyboard(REQUEST_ID, payload)
    assert (markup is not None) is can_retry


async def test_the_card_is_changed_before_the_attempt_starts() -> None:
    order: list[Any] = []
    callback = _tap(order)

    await on_retry(callback, _Backend(order))  # type: ignore[arg-type]

    assert order == [
        ("🔁 Trying again…", None),
        (
            REQUEST_ID,
            {
                "telegram_user_id": 7,
                "telegram_chat_id": 10,
                "telegram_message_id": 20,
            },
        ),
    ]
    callback.answer.assert_awaited_once_with()


@pytest.mark.parametrize(
    ("code", "button_stays"), [("not_retryable", False), ("not_ready", True)]
)
async def test_a_refusal_restores_the_card(code: str, button_stays: bool) -> None:
    order: list[Any] = []
    callback = _tap(order)

    await on_retry(callback, _Backend(order, refused(409, code)))  # type: ignore[arg-type]

    text, markup = order[-1]
    assert text == "❌ <b>Not found</b>"
    assert (markup is not None) is button_stays
    assert callback.answer.await_args.kwargs == {"show_alert": True}


async def test_a_malformed_button_is_refused() -> None:
    callback = SimpleNamespace(data="retry:x", message=None, answer=AsyncMock())
    await on_retry(callback, _Backend([]))  # type: ignore[arg-type]
    callback.answer.assert_awaited_once_with("Invalid selection", show_alert=True)
