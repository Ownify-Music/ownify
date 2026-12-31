"""Settings feature message templates (HTML)."""

from collections.abc import Iterable, Mapping
from typing import Any

from app.core.languages import language_label
from app.core.problems import problem_text
from app.core.settings_kit import SettingsSection, default_mark
from app.core.texts import catalogs, current_locale, plain, t
from app.features.settings.options import quiet_hours_text


def msg_settings(
    settings: Mapping[str, Any], sections: Iterable[SettingsSection] = ()
) -> str:
    """The main `/settings` screen: every setting, marked when default.

    Each extension section adds its line before the interface's.
    """
    values: Mapping[str, Any] = settings.get("values") or {}
    customized = set(settings.get("customized") or [])
    locked: Mapping[str, str] = settings.get("locked") or {}

    def mark(name: str) -> str:
        return "" if name in customized else default_mark()

    if "translation" in locked:
        translation = t(
            "settings-translation-locked", reason=problem_text(locked["translation"])
        )
    else:
        translation = t(
            "settings-translation", value=str(values.get("translation") or "auto")
        ) + mark("translation")
    mode = str(values.get("lyrics_mode") or "translated")
    theme = str(values.get("theme") or "system")
    language = language_label(str(values.get("target_language") or "?"))
    locale = str(values.get("interface_language") or current_locale())
    interface = catalogs().names.get(locale, locale)
    romanize = "on" if values.get("cjk_romanize") else "off"
    quiet = quiet_hours_text(str(values.get("quiet_hours") or "off"))
    lines = [
        t("settings-title"),
        "",
        translation,
        t("settings-language", language=language) + mark("target_language"),
        t("settings-mode", value=mode) + mark("lyrics_mode"),
        t("settings-romanize", value=romanize) + mark("cjk_romanize"),
        *(section.summary(values, mark) for section in sections),
        t("settings-quiet", hours=quiet) + mark("quiet_hours"),
        t("settings-interface", language=interface)
        + ("" if "interface_language" in customized else _as_in_telegram()),
        t("settings-theme", value=theme) + mark("theme"),
    ]
    return "\n".join(lines)


def _as_in_telegram() -> str:
    """Appended to the interface language while it follows Telegram (HTML)."""
    return f" · {t('settings-interface-follows')}"


def msg_settings_language_menu() -> str:
    return t("settings-language-menu")


def msg_settings_messages_menu() -> str:
    return t("settings-messages-menu")


def msg_settings_mode_menu() -> str:
    return t("settings-mode-menu")


def msg_settings_interface_menu() -> str:
    """Names the machine translations only while there are some."""
    text = t("settings-interface-menu")
    if catalogs().reviewed >= catalogs().names.keys():
        return text
    return f"{text}\n\n{t('settings-interface-machine')}"


def msg_settings_language_usage() -> str:
    return t("settings-language-usage")


def msg_settings_saved() -> str:
    return plain("settings-saved-alert")
