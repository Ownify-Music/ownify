"""Texts and buttons of the settings of the server.

Every button carries `srv:{key}:{value}` (``-`` = the value of ``.env``); a
switch that returns to that value sends ``-``, so nothing stays changed.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.callbacks import encode_server
from app.core.keyboards import paged_choices, rows_that_fit
from app.core.languages import LYRICS_LANGUAGES, language_label
from app.core.settings_kit import (
    DEFAULT,
    LYRICS_MODES,
    MENU,
    MENU_MAIN,
    ServerSection,
    current,
    default_mark,
    server_back,
    server_button,
    setting_button,
)
from app.core.texts import catalogs, plain, t
from app.features.server_settings.limits import LIMITS, LIMITS_MENU, parse_limit

Settings = Mapping[str, Any]
Screen = tuple[str, InlineKeyboardMarkup]

LANGUAGE = "lang"
INTERFACE = "ui"
MODE = "mode"
#: an empty lyrics language: that of each person's interface
AS_INTERFACE = "ui"

#: short callback key → the backend's setting that is on or off
SWITCHES: dict[str, str] = {
    "tr": "lyrics_translation_enabled",
    "rom": "lyrics_cjk_romanize",
}
_SWITCH_BUTTONS = {
    "tr": "server-translation-button",
    "rom": "settings-romanize-button",
}


def _values(settings: Settings) -> Mapping[str, Any]:
    return settings.get("values") or {}


def _or_default(settings: Settings, name: str, value: Any, code: str) -> str:
    """``code``, or ``-`` when ``value`` is what ``.env`` says."""
    return DEFAULT if (settings.get("defaults") or {}).get(name) == value else code


def main_screen(settings: Settings, sections: Sequence[ServerSection] = ()) -> Screen:
    values = _values(settings)
    customized = set(settings.get("customized") or [])

    def mark(name: str) -> str:
        return "" if name in customized else default_mark()

    def on_off(name: str) -> str:
        return "on" if values.get(name) else "off"

    language = str(values.get("lyrics_target_language") or "")
    locale = str(values.get("interface_default_language") or "en")
    lines = [
        t("server-title"),
        "",
        t("server-translation", value=on_off("lyrics_translation_enabled"))
        + mark("lyrics_translation_enabled"),
        "",
        t("server-defaults-title"),
        t(
            "settings-language",
            language=language_label(language)
            if language
            else plain("server-language-as-interface"),
        )
        + mark("lyrics_target_language"),
        t("settings-mode", value=str(values.get("lyrics_mode") or "translated"))
        + mark("lyrics_mode"),
        t("settings-romanize", value=on_off("lyrics_cjk_romanize"))
        + mark("lyrics_cjk_romanize"),
        t("settings-interface", language=catalogs().names.get(locale, locale))
        + mark("interface_default_language"),
    ]
    mode = values.get("lyrics_mode")
    other = next(item for item in LYRICS_MODES if item != mode)
    rows = [
        [_switch(settings, "tr")],
        [
            server_button(plain("settings-language-button"), MENU, LANGUAGE),
            server_button(plain("settings-interface-button"), MENU, INTERFACE),
        ],
        [
            server_button(
                f"📝 {plain(f'settings-mode-{other}-button')}",
                MODE,
                _or_default(settings, "lyrics_mode", other, other),
            )
        ],
        [_switch(settings, "rom")],
        [server_button(plain("server-limits-button"), MENU, LIMITS_MENU)],
        *(
            [server_button(plain(section.button), MENU, section.menu)]
            for section in sections
        ),
        [setting_button(plain("settings-back-button"), MENU, MENU_MAIN)],
    ]
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)


def _switch(settings: Settings, key: str) -> InlineKeyboardButton:
    name = SWITCHES[key]
    target = not _values(settings).get(name)
    return server_button(
        plain(_SWITCH_BUTTONS[key], target="on" if target else "off"),
        key,
        _or_default(settings, name, target, str(int(target))),
    )


def language_screen(settings: Settings, page: int) -> Screen:
    chosen = _values(settings).get("lyrics_target_language") or ""
    buttons = [
        server_button(
            current(plain("server-language-as-interface"), not chosen),
            LANGUAGE,
            AS_INTERFACE,
        ),
        *(
            server_button(current(language_label(code), code == chosen), LANGUAGE, code)
            for code in LYRICS_LANGUAGES
        ),
    ]
    return t("server-language-menu"), _choices(buttons, page, LANGUAGE)


def interface_screen(settings: Settings, page: int) -> Screen:
    chosen = _values(settings).get("interface_default_language")
    buttons = [
        server_button(current(name, locale == chosen), INTERFACE, locale.lower())
        for locale, name in catalogs().names.items()
    ]
    return t("server-interface-menu"), _choices(buttons, page, INTERFACE)


def _choices(
    buttons: Sequence[InlineKeyboardButton], page: int, menu: str
) -> InlineKeyboardMarkup:
    """One page of values, ``[ ↩️ Default ]`` and ``[ ‹ Back ]``."""
    rows = paged_choices(buttons, page, lambda to: encode_server(MENU, f"{menu}.{to}"))
    default = [server_button(plain("settings-default-button"), menu, DEFAULT)]
    return InlineKeyboardMarkup(
        inline_keyboard=rows_that_fit([*rows, default, server_back()])
    )


def parse_change(key: str, value: str) -> dict[str, Any] | None:
    """The backend's change for a tapped value; ``None`` if it is not allowed."""
    names = {
        **SWITCHES,
        LANGUAGE: "lyrics_target_language",
        MODE: "lyrics_mode",
        INTERFACE: "interface_default_language",
        **{key: limit[0] for key, limit in LIMITS.items()},
    }
    name = names.get(key)
    if name is None:
        return None
    if value == DEFAULT:
        return {name: None}
    parsed = _parse(key, value)
    return None if parsed is None else {name: parsed}


def _parse(key: str, value: str) -> Any:
    if key in LIMITS:
        return parse_limit(key, value)
    if key in SWITCHES:
        return {"1": True, "0": False}.get(value)
    if key == MODE:
        return value if value in LYRICS_MODES else None
    if key == INTERFACE:
        return next((x for x in catalogs().locales if x.lower() == value), None)
    if value == AS_INTERFACE:
        return ""
    return value if value in LYRICS_LANGUAGES else None
