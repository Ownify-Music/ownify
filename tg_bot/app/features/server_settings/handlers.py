"""The settings of the server: `[ 🛠 Server ]` of `/settings`.

A tap opens a sub-menu (`srv:menu:{name}`) or changes one setting for
everybody (`srv:{key}:{value}`); the screen is edited in place. The backend
refuses everybody but administrators.
"""

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app.core.answers import alerted, quietly
from app.core.backend_client import BackendClient
from app.core.callbacks import decode_server
from app.core.messages import (
    alert_invalid_selection,
)
from app.core.settings_kit import MENU, MENU_MAIN, ServerSection
from app.core.texts import plain
from app.extensions import BotRegistry
from app.features.server_settings.limits import (
    LIMITS,
    LIMITS_MENU,
    limit_screen,
    limits_screen,
)
from app.features.server_settings.screens import (
    INTERFACE,
    LANGUAGE,
    Screen,
    interface_screen,
    language_screen,
    main_screen,
    parse_change,
)

logger = logging.getLogger(__name__)

router = Router(name="server_settings")

_PAGED = {LANGUAGE: language_screen, INTERFACE: interface_screen}


@router.callback_query(F.data.startswith("srv:"))
async def on_server_tap(
    callback: CallbackQuery,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
) -> None:
    """Open a sub-menu or change one setting of the server."""
    sections = tuple(extensions.server_sections) if extensions is not None else ()
    decoded = decode_server(callback.data or "")
    async with alerted(callback):
        done = decoded is not None and await _handle(
            callback, backend_client, sections, *decoded
        )
        if not done:
            await callback.answer(alert_invalid_selection(), show_alert=True)


async def _handle(
    callback: CallbackQuery,
    backend_client: BackendClient,
    sections: Sequence[ServerSection],
    key: str,
    value: str,
) -> bool:
    """Do what the tap says; ``False`` when it says nothing known."""
    user_id = callback.from_user.id
    settings: Mapping[str, Any] = await backend_client.get_server_settings(user_id)
    menu, note = value, None
    if key != MENU:
        owner = next((item for item in sections if key in item.keys), None)
        change = (
            owner.change(key, value, settings) if owner else parse_change(key, value)
        )
        if change is None:
            return False
        settings = await backend_client.update_server_settings(user_id, change)
        menu = owner.menu if owner else LIMITS_MENU if key in LIMITS else MENU_MAIN
        note = plain("settings-saved-alert")
    screen = await _screen(menu, settings, sections, backend_client)
    if screen is None:
        return False
    await callback.answer(note)
    if isinstance(callback.message, Message):
        text, keyboard = screen
        await quietly(callback.message.edit_text, text, reply_markup=keyboard)
    return True


async def _screen(
    menu: str,
    settings: Mapping[str, Any],
    sections: Sequence[ServerSection],
    backend_client: BackendClient,
) -> Screen | None:
    if menu == MENU_MAIN:
        return main_screen(settings, sections)
    name, _, page = menu.partition(".")
    if name in _PAGED:
        return _PAGED[name](settings, int(page) if page.isdigit() else 1)
    if menu == LIMITS_MENU:
        return limits_screen(settings)
    if menu in LIMITS:
        return limit_screen(settings, menu)
    for section in sections:
        if section.menu == menu:
            return await section.screen(settings, backend_client)
    return None
