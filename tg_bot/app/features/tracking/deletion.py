"""Deleting the files of a request, from its `/status` card.

The card itself becomes the question and then the answer. A question that has
been standing for long is asked again: what it says may be true no more.
"""

import logging
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.core.answers import alerted, quietly
from app.core.backend_client import BackendClient
from app.core.callbacks import decode_deletion, encode_deletion
from app.core.formatting import file_size
from app.core.messages import (
    alert_invalid_selection,
    esc,
    fit_message,
    msg_failed_titles,
    name_or_unknown,
)
from app.core.texts import plain, t
from app.extensions import BotRegistry
from app.features.tracking.card import status_card

logger = logging.getLogger(__name__)

router = Router(name="deletion")

QUESTION_LIFETIME = timedelta(hours=1)


def msg_question(preview: Mapping[str, Any]) -> str:
    """What is deleted and what follows from it."""
    names = [
        " — ".join(
            esc(str(part)) for part in (item.get("artist"), item.get("title")) if part
        )
        or esc(name_or_unknown(None))
        for item in preview.get("items") or []
    ]
    lines = [
        f"🗑 <b>{t('deletion-title')}</b>",
        *names,
        "",
        t("deletion-tracks", count=int(preview.get("tracks") or 0)),
        *_consequences(preview),
        t("deletion-final"),
    ]
    return fit_message("\n".join(lines))


def _consequences(preview: Mapping[str, Any]) -> list[str]:
    lines = []
    for key, text in (
        ("free_bytes", "deletion-frees"),
        ("shared_bytes", "deletion-shared"),
    ):
        if size := int(preview.get(key) or 0):
            lines.append(t(text, size=file_size(size)))
    if unknown := int(preview.get("unknown_tracks") or 0):
        lines.append(t("deletion-unknown", count=unknown))
    if preview.get("requested_by_others"):
        lines.append(t("deletion-others"))
    return lines


def msg_deleted(result: Mapping[str, Any]) -> str:
    """What went and what could not be removed."""
    failed: Sequence[Any] = result.get("failed") or []
    count = int(result.get("tracks") or 0) - len(failed)
    size = file_size(int(result.get("free_bytes") or 0))
    lines = [f"🗑 {t('deletion-done', count=count, size=size)}"]
    if failed:
        lines.append(msg_failed_titles("deletion-failed", failed))
    return fit_message("\n".join(lines))


def question_keyboard(request_id: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for step, text in (("delete", "delete-button"), ("keep", "cancel-button")):
        builder.button(
            text=plain(text), callback_data=encode_deletion(step, request_id)
        )
    return builder.adjust(2).as_markup()


@router.callback_query(F.data.startswith("del:"))
async def on_deletion(
    callback: CallbackQuery,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
) -> None:
    """Ask, delete or bring the card back; a refusal is an alert."""
    found = decode_deletion(callback.data or "")
    if found is None or not isinstance(callback.message, Message):
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    step, request_id = found
    note = None
    if step == "delete" and _is_old(callback.message):
        step, note = "ask", plain("deletion-ask-again")
    async with alerted(callback):
        text, markup = await _next(
            step, request_id, callback.from_user.id, backend_client, extensions
        )
        await quietly(callback.message.edit_text, text, reply_markup=markup)
        await callback.answer(note, show_alert=note is not None)


async def _next(
    step: str,
    request_id: str,
    user_id: int,
    backend_client: BackendClient,
    extensions: BotRegistry | None,
) -> tuple[str, InlineKeyboardMarkup | None]:
    if step == "ask":
        preview = await backend_client.preview_deletion(request_id, user_id)
        return msg_question(preview), question_keyboard(request_id)
    if step == "delete":
        return msg_deleted(await backend_client.delete_files(request_id, user_id)), None
    request = await backend_client.get_request(request_id, telegram_user_id=user_id)
    return status_card(request, extensions)


def _is_old(message: Message) -> bool:
    """Whether the question stands longer than its lifetime."""
    asked = (
        datetime.fromtimestamp(message.edit_date, UTC)
        if message.edit_date
        else message.date
    )
    return datetime.now(UTC) - asked > QUESTION_LIFETIME
