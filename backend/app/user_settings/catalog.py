"""The core settings a user can change, their defaults and master switches.

Extensions add their own settings (``ExtensionRegistry.add_user_settings``);
:class:`~app.user_settings.service.UserSettingsService` serves both.

Every setting has a default taken from ``.env`` (:class:`app.config.Settings`);
a user's own value overrides it, and a server-wide master switch can lock a
setting for everybody (``LYRICS_TRANSLATION_ENABLED=false`` locks
``translation``, ``WEEKLY_ALBUM_DAY=none`` ``weekly_album``). Value validation lives in the API schema; this module only
knows the keys, the defaults and the locks.
"""

from __future__ import annotations

from typing import Any

from app.config import Settings
from app.core.problems import Problem
from app.lyrics.language import normalize_language_code
from app.user_settings.locale import language_of

TRANSLATION = "translation"
TARGET_LANGUAGE = "target_language"
LYRICS_MODE = "lyrics_mode"
CJK_ROMANIZE = "cjk_romanize"
THEME = "theme"
INTERFACE_LANGUAGE = "interface_language"
WEEKLY_ALBUM = "weekly_album"
NOTIFY_LYRICS = "notify_lyrics"
NOTIFY_SCANS = "notify_scans"
QUIET_HOURS = "quiet_hours"

SETTING_KEYS: tuple[str, ...] = (
    TRANSLATION,
    TARGET_LANGUAGE,
    LYRICS_MODE,
    CJK_ROMANIZE,
    THEME,
    INTERFACE_LANGUAGE,
    WEEKLY_ALBUM,
    NOTIFY_LYRICS,
    NOTIFY_SCANS,
    QUIET_HOURS,
)

TRANSLATION_AUTO = "auto"
# Effective value while the master switch is off (never stored).
TRANSLATION_OFF = "off"
THEME_SYSTEM = "system"
# How rows written by older versions say "system".
THEME_TELEGRAM = "telegram"


def server_defaults(
    settings: Settings, followed_locale: str, locale: str
) -> dict[str, Any]:
    """Each setting's value for a user who never chose one.

    From ``.env``, except the languages: the interface follows Telegram
    (``followed_locale``), and without ``LYRICS_TARGET_LANGUAGE`` the lyrics
    follow the interface (``locale``, the user's choice included).
    """
    lyrics_language = settings.lyrics_target_language.strip() or language_of(locale)
    return {
        TRANSLATION: TRANSLATION_AUTO,
        TARGET_LANGUAGE: normalize_language_code(lyrics_language),
        LYRICS_MODE: settings.lyrics_mode,
        CJK_ROMANIZE: settings.lyrics_cjk_romanize,
        THEME: THEME_SYSTEM,
        INTERFACE_LANGUAGE: followed_locale,
        WEEKLY_ALBUM: True,
        NOTIFY_LYRICS: True,
        NOTIFY_SCANS: True,
        QUIET_HOURS: "off",
    }


def locked_settings(settings: Settings) -> dict[str, str]:
    """Settings the server forbids users to change, with the problem code."""
    locked: dict[str, str] = {}
    if not settings.lyrics_translation_enabled:
        locked[TRANSLATION] = str(Problem.TRANSLATION_DISABLED)
    if settings.weekly_album_day == "none":
        locked[WEEKLY_ALBUM] = str(Problem.WEEKLY_ALBUM_DISABLED)
    return locked
