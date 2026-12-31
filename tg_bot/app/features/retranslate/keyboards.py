"""Language picker keyboard for the translation-language flow.

The callback payloads are produced by the shared codecs in `core.callbacks`,
the languages and their order by `core.languages`.
"""

import logging
from collections.abc import Mapping
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.backend_client import BackendClient, BackendError
from app.core.callbacks import (
    encode_lang_force,
    encode_lang_page,
    encode_lang_pick,
)
from app.core.keyboards import paged_choices
from app.core.languages import language_label, offered_languages
from app.core.texts import plain

logger = logging.getLogger(__name__)


def build_language_picker(
    request_id: str, settings: Mapping[str, Any], page: int = 1
) -> InlineKeyboardMarkup:
    """One page of the languages and the force toggle under it.

    A language button carries `lang:{request_id}:{code}`; the toggle
    carries `langf:{request_id}` (no language: the user's own applies).
    """
    languages = [
        InlineKeyboardButton(
            text=language_label(code), callback_data=encode_lang_pick(request_id, code)
        )
        for code in offered_languages(settings)
    ]
    force = InlineKeyboardButton(
        text=plain("retranslate-all-button"),
        callback_data=encode_lang_force(request_id),
    )
    rows = paged_choices(
        languages, page, lambda number: encode_lang_page(request_id, number)
    )
    return InlineKeyboardMarkup(inline_keyboard=[*rows, [force]])


async def language_picker_for(
    backend_client: BackendClient, telegram_user_id: int, request_id: str, page: int = 1
) -> InlineKeyboardMarkup:
    """The picker in the user's order; the plain order when it is unknown."""
    try:
        settings = await backend_client.get_settings(telegram_user_id)
    except BackendError as error:
        logger.warning("language picker without the user's settings: %s", error.detail)
        settings = {}
    return build_language_picker(request_id, settings, page)
