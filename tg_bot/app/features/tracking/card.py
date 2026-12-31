"""The card of `/status`: a request's detail with the buttons it can have."""

from collections.abc import Mapping
from typing import Any

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.core.callbacks import encode_deletion, encode_retry
from app.core.texts import plain
from app.extensions import BotRegistry
from app.features.tracking.messages import msg_request_detail

_FINISHED = frozenset({"completed", "completed_partial", "failed", "cancelled"})


def status_card(
    request: Mapping[str, Any], extensions: BotRegistry | None = None
) -> tuple[str, InlineKeyboardMarkup | None]:
    """The text of the card with `Retry` and `Delete from the library`.

    Only here: the final card of a request gets no button that destroys
    something.
    """
    request_id = str(request.get("request_id"))
    builder = InlineKeyboardBuilder()
    if request.get("can_retry"):
        builder.button(
            text=plain("retry-button"), callback_data=encode_retry(request_id)
        )
    if request.get("status") in _FINISHED and request.get("tracks"):
        builder.button(
            text=plain("status-delete-button"),
            callback_data=encode_deletion("ask", request_id),
        )
    keyboard = builder.adjust(1).as_markup()
    return (
        msg_request_detail(request, extensions),
        keyboard if keyboard.inline_keyboard else None,
    )
