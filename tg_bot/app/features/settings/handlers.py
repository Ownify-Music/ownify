"""`/settings`: the user's own settings as an inline keyboard edited in place.

`/settings` sends the main screen; a tap either opens a sub-menu
(`set:menu:{name}`) or changes one setting (`set:{key}:{value}`, ``-`` = the
server default) and redraws the main screen from the backend's answer.
`/settings language xx` sets any language code. Every call acts for the
sender or the tapper — a user can only see and change their own settings.
"""

import logging
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from app.core.access import AccessList
from app.core.answers import alerted, explained, quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.callbacks import decode_setting
from app.core.identity import require_user_id
from app.core.keyboards import rows_that_fit
from app.core.messages import (
    alert_invalid_selection,
    render_backend_error,
)
from app.core.middlewares.locale import LocaleCache
from app.core.problems import problem_text
from app.core.remote_extensions import RemoteContainers, settings_rows
from app.core.settings_kit import MessageSwitch, SettingsSection, server_button
from app.core.texts import current_locale, known_locale, plain, use_locale
from app.extensions import BotRegistry
from app.features.settings.keyboards import (
    build_interface_menu,
    build_language_menu,
    build_messages_menu,
    build_mode_menu,
    build_settings_main,
)
from app.features.settings.messages import (
    msg_settings,
    msg_settings_interface_menu,
    msg_settings_language_menu,
    msg_settings_language_usage,
    msg_settings_messages_menu,
    msg_settings_mode_menu,
    msg_settings_saved,
)
from app.features.settings.options import (
    MENU,
    MENU_INTERFACE,
    MENU_LANGUAGE,
    MENU_MAIN,
    MENU_MESSAGES,
    MENU_MODE,
    is_message_key,
    parse_change,
    split_page,
)

logger = logging.getLogger(__name__)

router = Router(name="settings")

Settings = Mapping[str, Any]
_Rows = Sequence[list[InlineKeyboardButton]]
_Screen = tuple[Callable[[Settings], str], Callable[[Settings], InlineKeyboardMarkup]]

# the menus with pages: the text and ``keyboard(settings, page)``
_PAGED: dict[
    str, tuple[Callable[[], str], Callable[[Settings, int], InlineKeyboardMarkup]]
] = {
    MENU_LANGUAGE: (msg_settings_language_menu, build_language_menu),
    MENU_INTERFACE: (msg_settings_interface_menu, build_interface_menu),
}


def _sections(extensions: BotRegistry | None) -> tuple[SettingsSection, ...]:
    return tuple(extensions.settings_sections) if extensions is not None else ()


def _switches(extensions: BotRegistry | None) -> tuple[MessageSwitch, ...]:
    return tuple(extensions.message_switches) if extensions is not None else ()


def _screen(
    menu: str,
    sections: tuple[SettingsSection, ...],
    modules: _Rows = (),
    switches: tuple[MessageSwitch, ...] = (),
) -> _Screen | None:
    """The text and keyboard builders of ``menu`` (core or an extension's)."""
    if menu == MENU_MAIN:
        return (
            lambda s: msg_settings(s, sections),
            lambda s: build_settings_main(s, sections, modules),
        )
    if menu == MENU_MODE:
        return (lambda _s: msg_settings_mode_menu(), build_mode_menu)
    if menu == MENU_MESSAGES:
        return (
            lambda _s: msg_settings_messages_menu(),
            lambda s: build_messages_menu(s, switches),
        )
    name, page = split_page(menu)
    if name in _PAGED:
        text, keyboard = _PAGED[name]
        return (lambda _s: text(), lambda s: keyboard(s, page))
    for section in sections:
        if section.menu == menu:
            return _section_screen(section)
    return None


async def _more_rows(
    remotes: RemoteContainers | None,
    access: AccessList | None,
    backend_client: BackendClient,
    user_id: int,
) -> _Rows:
    """A button per module container that has settings, and the server's."""
    rows: list[list[InlineKeyboardButton]] = []
    if remotes is not None:
        rows.extend(settings_rows(await remotes.get(backend_client, user_id)))
    if access is not None and await access.is_admin(user_id):
        rows.append([server_button(plain("server-button"), MENU, MENU_MAIN)])
    return rows


def _section_screen(section: SettingsSection) -> _Screen:
    def keyboard(settings: Settings) -> InlineKeyboardMarkup:
        rows = section.keyboard(settings).inline_keyboard
        return InlineKeyboardMarkup(inline_keyboard=rows_that_fit(rows))

    return (lambda _s: section.text(), keyboard)


def render_settings_error(exc: BackendError) -> str:
    """Map a settings failure: a value the backend refuses in any way is invalid."""
    if exc.status_code == 422:
        return f"⚠️ {problem_text('invalid_setting')}"
    return render_backend_error(exc)


@router.message(Command("settings"))
async def on_settings(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
    locales: LocaleCache | None = None,
    remotes: RemoteContainers | None = None,
    access: AccessList | None = None,
) -> None:
    """Show the settings screen, or set the language (`/settings language xx`)."""
    async with explained(message, render_settings_error):
        user_id = require_user_id(message)
        args = (command.args or "").split()
        if args and args[0].lower() == "language":
            if len(args) != 2:
                await message.answer(msg_settings_language_usage())
                return
            settings = await backend_client.update_settings(
                user_id, {"target_language": args[1]}
            )
        else:
            settings = await backend_client.get_settings(user_id)
        if locales is not None:
            locales.refresh_from(user_id, settings)
        sections = _sections(extensions)
        modules = await _more_rows(remotes, access, backend_client, user_id)
        await message.answer(
            msg_settings(settings, sections),
            reply_markup=build_settings_main(settings, sections, modules),
        )


@router.callback_query(F.data.startswith("set:"))
async def on_settings_tap(
    callback: CallbackQuery,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
    locales: LocaleCache | None = None,
    remotes: RemoteContainers | None = None,
    access: AccessList | None = None,
) -> None:
    """Open a sub-menu or change one setting, editing the screen in place."""
    sections, switches = _sections(extensions), _switches(extensions)
    decoded = decode_setting(callback.data or "")
    if decoded is None:
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    key, value = decoded
    async with alerted(callback, render_settings_error):
        if key == MENU:
            await _show(
                callback, backend_client, value, sections, switches, remotes, access
            )
            return
        change = parse_change(key, value, sections, switches)
        if change is None:
            await callback.answer(alert_invalid_selection(), show_alert=True)
            return
        settings = await backend_client.update_settings(callback.from_user.id, change)
        if locales is not None:
            locales.refresh_from(callback.from_user.id, settings)
        # a new interface language is seen at once
        with use_locale(_locale_in(settings)):
            await callback.answer(msg_settings_saved())
            if is_message_key(key, switches):
                # one seldom switches a single kind
                screen = _screen(MENU_MESSAGES, sections, switches=switches)
                await _edit(callback, screen, settings)
                return
            if remotes is not None:
                # its texts may be in another language
                remotes.forget(callback.from_user.id)
            modules = await _more_rows(
                remotes, access, backend_client, callback.from_user.id
            )
            await _edit(callback, _screen(MENU_MAIN, sections, modules), settings)


def _locale_in(settings: Settings) -> str:
    """The interface language of an answer; the current one when it has none."""
    chosen = (settings.get("values") or {}).get("interface_language")
    return known_locale(str(chosen)) if chosen else current_locale()


async def _show(
    callback: CallbackQuery,
    backend_client: BackendClient,
    menu: str,
    sections: tuple[SettingsSection, ...],
    switches: tuple[MessageSwitch, ...],
    remotes: RemoteContainers | None,
    access: AccessList | None,
) -> None:
    """Redraw the screen as ``menu`` with fresh settings."""
    modules: _Rows = ()
    if menu == MENU_MAIN:
        modules = await _more_rows(
            remotes, access, backend_client, callback.from_user.id
        )
    screen = _screen(menu, sections, modules, switches)
    if screen is None:
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    settings = await backend_client.get_settings(callback.from_user.id)
    await callback.answer()
    await _edit(callback, screen, settings)


async def _edit(
    callback: CallbackQuery, screen: _Screen | None, settings: Settings
) -> None:
    """Edit the settings message in place (an unchanged screen is fine)."""
    if screen is None or not isinstance(callback.message, Message):
        return
    text_of, keyboard_of = screen
    await quietly(
        callback.message.edit_text,
        text_of(settings),
        reply_markup=keyboard_of(settings),
    )
