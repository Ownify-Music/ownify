"""The `/settings` screen's core settings: short callback keys, presets, parsing.

Callback data is `set:{short key}:{value}` (``-`` = back to the server
default); this module maps the short keys to the backend's setting names and
turns a callback value into the value the backend expects. Presets are
buttons — free text is accepted only for the language
(`/settings language xx`).
"""

import re
from collections.abc import Iterable
from typing import Any

from app.core.settings_kit import (
    DEFAULT,
    LYRICS_MODES,
    MENU,
    MENU_MAIN,
    MessageSwitch,
    SettingsSection,
)
from app.core.texts import catalogs, plain

__all__ = ["DEFAULT", "MENU", "MENU_MAIN"]

TRANSLATION = "tr"
LANGUAGE = "lang"
MODE = "mode"
ROMANIZE = "rom"
THEME = "theme"
INTERFACE = "ui"
WEEKLY = "week"
QUIET = "quiet"
LYRICS_READY = "nlyrics"
SCANS = "nscans"

#: Short callback key → backend setting name.
SETTING_NAMES: dict[str, str] = {
    TRANSLATION: "translation",
    LANGUAGE: "target_language",
    MODE: "lyrics_mode",
    ROMANIZE: "cjk_romanize",
    THEME: "theme",
    INTERFACE: "interface_language",
    WEEKLY: "weekly_album",
    QUIET: "quiet_hours",
    LYRICS_READY: "notify_lyrics",
    SCANS: "notify_scans",
}

#: The core's kinds of messages, as they stand in the Messages sub-menu.
MESSAGE_SWITCHES = (
    MessageSwitch(LYRICS_READY, "notify_lyrics", "notify-lyrics"),
    MessageSwitch(SCANS, "notify_scans", "notify-scans"),
    MessageSwitch(WEEKLY, "weekly_album", "weekly-title"),
)
QUIET_OFF = "off"
#: Quiet hours to choose from; the Mini App offers any.
QUIET_PRESETS = (QUIET_OFF, "22-07", "22-08", "23-07", "23-08", "00-08")
_QUIET_HOURS = re.compile(r"([01]\d|2[0-3])-([01]\d|2[0-3])")

#: Sub-menus reachable from the main screen.
MENU_LANGUAGE = "lang"
MENU_MODE = "mode"
MENU_INTERFACE = "ui"
MENU_MESSAGES = "msg"

THEMES = ("system", "light", "dark")

_ALLOWED: dict[str, tuple[str, ...]] = {
    TRANSLATION: ("auto", "manual"),
    MODE: LYRICS_MODES,
    ROMANIZE: ("1", "0"),
    THEME: THEMES,
}


def quiet_hours_text(hours: str) -> str:
    """``23-08`` → "23:00–08:00"."""
    if hours == QUIET_OFF:
        return plain("settings-quiet-off")
    start, _, end = hours.partition("-")
    return f"{start}:00–{end}:00"


def parse_change(
    key: str,
    value: str,
    sections: Iterable[SettingsSection] = (),
    switches: Iterable[MessageSwitch] = (),
) -> dict[str, Any] | None:
    """The backend change for a tapped `set:{key}:{value}`; ``None`` if invalid.

    ``-`` restores the default (``None``); a language is any two-letter code
    (the backend normalizes and validates it). A key of an extension's
    section is parsed by that section; ``switches`` are the extensions' kinds
    of messages.
    """
    for switch in (*MESSAGE_SWITCHES, *switches):
        if switch.key == key:
            on = {DEFAULT: None, "1": True, "0": False}
            return {switch.setting: on[value]} if value in on else None
    name = SETTING_NAMES.get(key)
    if name is None:
        return _parse_section_change(key, value, sections)
    if value == DEFAULT:
        return {name: None}
    if key == INTERFACE:
        return {name: locale} if (locale := _locale_of(value)) else None
    if key == LANGUAGE:
        return {name: value} if len(value) == 2 and value.isalpha() else None
    if key == QUIET:
        hours = _QUIET_HOURS.fullmatch(value)
        valid = value == QUIET_OFF or (hours and hours[1] != hours[2])
        return {name: value} if valid else None
    if value not in _ALLOWED[key]:
        return None
    if key == ROMANIZE:
        return {name: value == "1"}
    return {name: value}


def _locale_of(value: str) -> str | None:
    """The interface locale of a callback value, which is lower case (`pt-br`)."""
    return next((item for item in catalogs().locales if item.lower() == value), None)


def is_message_key(key: str, switches: Iterable[MessageSwitch] = ()) -> bool:
    """Whether a changed key belongs to the Messages sub-menu."""
    return key == QUIET or any(
        item.key == key for item in (*MESSAGE_SWITCHES, *switches)
    )


def split_page(menu: str) -> tuple[str, int]:
    """The menu and its page: `lang.2` is the second page of `lang`."""
    name, _, page = menu.partition(".")
    return name, int(page) if page.isdigit() else 1


def _parse_section_change(
    key: str, value: str, sections: Iterable[SettingsSection]
) -> dict[str, Any] | None:
    for section in sections:
        name = section.keys.get(key)
        if name is None:
            continue
        if value == DEFAULT:
            return {name: None}
        parsed = section.parse(key, value)
        return None if parsed is None else {name: parsed}
    return None
