"""Inline keyboards of the `/settings` screen and its sub-menus.

Every button carries `set:{key}:{value}` (see `core.callbacks`); the current
value is marked with ``•``. A setting the backend locks has no buttons. The
extensions' sections add their buttons next to the interface's.
"""

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.callbacks import encode_setting
from app.core.keyboards import paged_choices, rows_that_fit
from app.core.languages import language_label, offered_languages
from app.core.settings_kit import (
    DEFAULT,
    LYRICS_MODES,
    MENU,
    MessageSwitch,
    SettingsSection,
)
from app.core.settings_kit import current as _current
from app.core.settings_kit import footer as _footer
from app.core.settings_kit import setting_button as _button
from app.core.texts import catalogs, plain
from app.features.settings.options import (
    INTERFACE,
    LANGUAGE,
    MENU_INTERFACE,
    MENU_LANGUAGE,
    MENU_MAIN,
    MENU_MESSAGES,
    MENU_MODE,
    MESSAGE_SWITCHES,
    MODE,
    QUIET,
    QUIET_OFF,
    QUIET_PRESETS,
    ROMANIZE,
    SETTING_NAMES,
    THEME,
    THEMES,
    TRANSLATION,
    quiet_hours_text,
)

INTERFACE_SETTING = SETTING_NAMES[INTERFACE]


def build_settings_main(
    settings: Mapping[str, Any],
    sections: Iterable[SettingsSection] = (),
    modules: Iterable[list[InlineKeyboardButton]] = (),
) -> InlineKeyboardMarkup:
    """Main screen: the switches, the sub-menu buttons and the modules' rows."""
    values: Mapping[str, Any] = settings.get("values") or {}
    defaults: Mapping[str, Any] = settings.get("defaults") or {}
    rows: list[list[InlineKeyboardButton]] = []
    if "translation" not in (settings.get("locked") or {}):
        target = "manual" if values.get("translation") == "auto" else "auto"
        value = DEFAULT if target == defaults.get("translation") else target
        rows.append(
            [
                _button(
                    plain("settings-translation-button", target=target),
                    TRANSLATION,
                    value,
                )
            ]
        )
    rows.append(
        [
            _button(plain("settings-language-button"), MENU, MENU_LANGUAGE),
            _button(plain("settings-mode-button"), MENU, MENU_MODE),
            _toggle("settings-romanize-button", ROMANIZE, values, defaults),
        ]
    )
    rows.append(
        [
            _button(plain("settings-messages-button"), MENU, MENU_MESSAGES),
            *(
                _button(plain(section.button), MENU, section.menu)
                for section in sections
            ),
            _button(plain("settings-interface-button"), MENU, MENU_INTERFACE),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows_that_fit([*rows, *modules]))


def _toggle(
    text: str, key: str, values: Mapping[str, Any], defaults: Mapping[str, Any]
) -> InlineKeyboardButton:
    """Switches a setting that is on or off to the other state."""
    name = SETTING_NAMES[key]
    target = not bool(values.get(name))
    value = DEFAULT if target == defaults.get(name) else str(int(target))
    return _button(plain(text, target="on" if target else "off"), key, value)


def _menu(row: list[InlineKeyboardButton], key: str) -> InlineKeyboardMarkup:
    """A sub-menu: the values of one setting above the footer."""
    footer = _footer((plain("settings-default-button"), key))
    return InlineKeyboardMarkup(inline_keyboard=rows_that_fit([row, *footer]))


def build_language_menu(
    settings: Mapping[str, Any], page: int = 1
) -> InlineKeyboardMarkup:
    """One page of the lyrics languages, the user's own first."""
    chosen = (settings.get("values") or {}).get("target_language")
    buttons = [
        _button(_current(language_label(code), code == chosen), LANGUAGE, code)
        for code in offered_languages(settings)
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            *paged_choices(buttons, page, _turn(MENU_LANGUAGE)),
            *_footer((plain("settings-default-button"), LANGUAGE)),
        ]
    )


def _turn(menu: str) -> Callable[[int], str]:
    """The callback data that opens a page of ``menu`` (`set:menu:lang.2`)."""
    return lambda page: encode_setting(MENU, f"{menu}.{page}")


def build_messages_menu(
    settings: Mapping[str, Any], switches: Iterable[MessageSwitch] = ()
) -> InlineKeyboardMarkup:
    """The kinds of messages, each on or off, and the quiet hours.

    A kind that is locked for the whole server has no button.
    """
    values: Mapping[str, Any] = settings.get("values") or {}
    defaults: Mapping[str, Any] = settings.get("defaults") or {}
    locked = settings.get("locked") or {}
    rows: list[list[InlineKeyboardButton]] = []
    for item in (*MESSAGE_SWITCHES, *switches):
        if item.setting in locked:
            continue
        on = bool(values.get(item.setting, True))
        other = DEFAULT if defaults.get(item.setting) != on else str(int(not on))
        rows.append(
            [_button(f"{'✅' if on else '▫️'} {plain(item.label)}", item.key, other)]
        )
    chosen = str(values.get("quiet_hours") or QUIET_OFF)
    presets = [*QUIET_PRESETS, *({chosen} - set(QUIET_PRESETS))]
    hours = [
        _button(_current(quiet_hours_text(preset), preset == chosen), QUIET, preset)
        for preset in presets
    ]
    rows.extend(hours[at : at + 2] for at in range(0, len(hours), 2))
    rows.append([_button(plain("settings-back-button"), MENU, MENU_MAIN)])
    return InlineKeyboardMarkup(inline_keyboard=rows_that_fit(rows))


def build_mode_menu(settings: Mapping[str, Any]) -> InlineKeyboardMarkup:
    current = (settings.get("values") or {}).get("lyrics_mode")
    row = [
        _button(
            _current(plain(f"settings-mode-{mode}-button"), mode == current), MODE, mode
        )
        for mode in LYRICS_MODES
    ]
    return _menu(row, MODE)


def build_interface_menu(
    settings: Mapping[str, Any], page: int = 1
) -> InlineKeyboardMarkup:
    """The language of the interface in pages, and the theme of the Mini App.

    A machine-translated language carries ``*``; the text above explains it.
    """
    values = settings.get("values") or {}
    customized = settings.get("customized") or []
    chosen = values.get("interface_language") if INTERFACE_SETTING in customized else ""
    names, reviewed = catalogs().names, catalogs().reviewed
    languages = [
        _button(
            _current(plain("settings-interface-telegram-button"), not chosen),
            INTERFACE,
            DEFAULT,
        ),
        *(
            _button(
                _current(name if locale in reviewed else f"{name} *", locale == chosen),
                INTERFACE,
                locale.lower(),
            )
            for locale, name in names.items()
        ),
    ]
    themes = [
        _button(
            _current(
                plain(f"settings-theme-{theme}-button"), theme == values.get("theme")
            ),
            THEME,
            theme,
        )
        for theme in THEMES
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            *paged_choices(languages, page, _turn(MENU_INTERFACE)),
            *rows_that_fit([themes]),
            [_button(plain("settings-back-button"), MENU, MENU_MAIN)],
        ]
    )
