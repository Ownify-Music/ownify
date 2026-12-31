"""Tracking feature handlers: `/status`, `/history` and `/queue`."""

import logging
from collections.abc import Mapping
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from app.core.answers import alerted, explained, quietly
from app.core.backend_client import BackendClient
from app.core.callbacks import decode_history_page, encode_history_page
from app.core.identity import require_user_id
from app.core.keyboards import pager
from app.core.messages import (
    alert_invalid_selection,
)
from app.core.request_ids import is_request_id
from app.extensions import BotRegistry
from app.features.tracking.card import status_card
from app.features.tracking.messages import (
    msg_history,
    msg_no_requests,
    msg_queue,
    msg_status_usage,
)

logger = logging.getLogger(__name__)

router = Router(name="tracking")

HISTORY_LIMIT = 10
QUEUE_LIMIT = 15
# the longest search the backend takes is far above what a person types
QUERY_LIMIT = 100


async def _answer_detail(
    message: Message, request: Mapping[str, Any], extensions: BotRegistry | None
) -> None:
    text, markup = status_card(request, extensions)
    await message.answer(text, reply_markup=markup)


@router.message(Command("status"))
async def on_status(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
) -> None:
    """Handle `/status` — the latest request or a specific one by id.

    A supplied id must be a well-formed request id; anything else gets the
    usage hint and never reaches a backend URL.
    """
    async with explained(message):
        user_id = require_user_id(message)
        request_id = command.args.strip() if command.args else None
        if request_id and not is_request_id(request_id):
            await message.answer(msg_status_usage())
            return
        if request_id:
            request = await backend_client.get_request(
                request_id, telegram_user_id=user_id
            )
            await _answer_detail(message, request, extensions)
            return

        data = await backend_client.list_requests(user_id, limit=1)
        items = data.get("items") or []
        if not items:
            await message.answer(msg_no_requests())
            return
        latest = items[0]
        request = await backend_client.get_request(
            str(latest["request_id"]), telegram_user_id=user_id
        )
        await _answer_detail(message, request, extensions)


async def _history_page(
    backend_client: BackendClient,
    user_id: int,
    query: str,
    page: int,
    extensions: BotRegistry | None,
) -> tuple[str, InlineKeyboardMarkup | None]:
    """The text and the pager of one page of the user's requests."""
    data = await backend_client.list_requests(
        user_id, limit=HISTORY_LIMIT, offset=(page - 1) * HISTORY_LIMIT, query=query
    )
    pages = max(1, -(-int(data.get("total") or 0) // HISTORY_LIMIT))
    turns = pager(min(page, pages + 1), pages, encode_history_page)
    return (
        msg_history(data.get("items") or [], query, page, pages, extensions),
        InlineKeyboardMarkup(inline_keyboard=[turns]) if turns else None,
    )


@router.message(Command("history"))
async def on_history(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
) -> None:
    """Handle `/history` and `/history words` — the user's requests in pages."""
    async with explained(message):
        user_id = require_user_id(message)
        query = " ".join((command.args or "").split())[:QUERY_LIMIT]
        text, markup = await _history_page(
            backend_client, user_id, query, 1, extensions
        )
        await message.answer(text, reply_markup=markup)


@router.message(Command("queue"))
async def on_queue(
    message: Message,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
) -> None:
    """Handle `/queue` — what is under way for everybody."""
    async with explained(message):
        queue = await backend_client.get_queue(require_user_id(message), QUEUE_LIMIT)
        await message.answer(msg_queue(queue, extensions))


@router.callback_query(F.data.startswith("hist:"))
async def on_history_page(
    callback: CallbackQuery,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
) -> None:
    """Turn the page of a `/history` message in place."""
    page = decode_history_page(callback.data or "")
    if page is None or not isinstance(callback.message, Message):
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    async with alerted(callback):
        text, markup = await _history_page(
            backend_client,
            callback.from_user.id,
            query_of(callback.message),
            page,
            extensions,
        )
        await callback.answer()
        await quietly(callback.message.edit_text, text, reply_markup=markup)


def query_of(message: Message) -> str:
    """The words a `/history` message searches for, read from the message.

    Callback data has no room for them; the message shows them as its only
    ``<code>``. The invisible marks of a right-to-left text are not part of
    them.
    """
    for entity in message.entities or []:
        if entity.type == "code":
            words = entity.extract_from(message.text or "")
            return words.strip("\u2068\u2069 ")
    return ""
