"""Building blocks of the `/settings` screen, shared with the extensions.

The core's settings screen (``features/settings``) and an extension's own
section (``BotRegistry.add_settings_section``) build their buttons from the
same parts: `set:{key}:{value}` callbacks (``-`` = the server default), the
``•`` mark of the current value and the ``[ ↩️ Default ]`` / ``[ ‹ Back ]``
footer.
"""

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.backend_client import BackendClient
from app.core.callbacks import encode_server, encode_setting
from app.core.texts import plain, t

DEFAULT = "-"
MENU = "menu"
MENU_MAIN = "main"

#: How the lyrics are written: the translation alone, or under the original.
LYRICS_MODES = ("translated", "bilingual")


def default_mark() -> str:
    """Appended to a setting the user never changed (HTML)."""
    return f" · {t('settings-default-mark')}"


def setting_button(text: str, key: str, value: str) -> InlineKeyboardButton:
    """A button that sends `set:{key}:{value}`."""
    return InlineKeyboardButton(text=text, callback_data=encode_setting(key, value))


def current(text: str, selected: bool) -> str:
    """``text`` marked with ``•`` when it is the value in force."""
    return f"• {text}" if selected else text


def footer(*default_keys: tuple[str, str]) -> list[list[InlineKeyboardButton]]:
    """``[ ↩️ Default … ]`` buttons (label, key) plus ``[ ‹ Back ]``."""
    rows = [[setting_button(label, key, DEFAULT) for label, key in default_keys]]
    rows.append([setting_button(plain("settings-back-button"), MENU, MENU_MAIN)])
    return rows


def server_button(text: str, key: str, value: str) -> InlineKeyboardButton:
    """A button of the server's settings: `srv:{key}:{value}`."""
    return InlineKeyboardButton(text=text, callback_data=encode_server(key, value))


def server_back() -> list[InlineKeyboardButton]:
    """``[ ‹ Back ]`` to the main screen of the server's settings."""
    return [server_button(plain("settings-back-button"), MENU, MENU_MAIN)]


@dataclass(frozen=True)
class MessageSwitch:
    """A kind of messages a person can switch off (`/settings` → Messages).

    ``key`` is the short callback key, ``setting`` the backend's setting,
    ``label`` the id of its name.
    """

    key: str
    setting: str
    label: str


@dataclass(frozen=True)
class ServerSection:
    """An extension's own sub-menu of the settings of the server.

    ``menu`` is its short code (`srv:menu:{menu}`), ``button`` the id of its
    label. ``await screen(settings, backend_client)`` draws it from the
    backend's answer. ``change(key, value, settings)`` turns a tap on one of
    its ``keys`` into the backend's changes, ``None`` when it is not allowed;
    the sub-menu is drawn again afterwards.
    """

    menu: str
    button: str
    keys: frozenset[str]
    screen: Callable[
        [Mapping[str, Any], BackendClient],
        Awaitable[tuple[str, InlineKeyboardMarkup]],
    ]
    change: Callable[[str, str, Mapping[str, Any]], Mapping[str, Any] | None]


@dataclass(frozen=True)
class SettingsSection:
    """An extension's own sub-menu of `/settings`.

    ``menu`` is the sub-menu's short code (`set:menu:{menu}`) and ``button``
    the id of its label on the main screen; ``keys`` maps each short callback
    key to the backend's setting name. ``summary(values, mark)`` is the line on the
    main screen (``mark(name)`` gives :func:`default_mark` for a setting the
    user never changed), ``text()`` the sub-menu's header and
    ``keyboard(settings)`` its buttons. ``parse(key, value)`` turns a tapped
    value into the backend's value, ``None`` when it is not allowed (``-``,
    back to the default, is handled by the core). The functions run in the
    language of the user who looks at the screen.
    """

    menu: str
    button: str
    keys: Mapping[str, str]
    summary: Callable[[Mapping[str, Any], Callable[[str], str]], str]
    text: Callable[[], str]
    keyboard: Callable[[Mapping[str, Any]], InlineKeyboardMarkup]
    parse: Callable[[str, str], Any]
