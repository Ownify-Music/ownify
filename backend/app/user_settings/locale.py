"""Which language the interface shows a user.

The user's own choice wins, then the last language Telegram reported, then
``INTERFACE_DEFAULT_LANGUAGE``. The backend decides for both clients, because
it also writes notifications to people who are not talking to the bot at that
moment; the texts themselves live in the clients' catalogs.
"""

from __future__ import annotations

from typing import Any

from app.config import Settings

# The languages of ``locales/languages.json``, which the backend image does not
# contain; ``scripts/check_catalogs.py`` compares the two.
INTERFACE_LOCALES: tuple[str, ...] = (
    "en",
    "ru",
    "uk",
    "es",
    "de",
    "fr",
    "pt-BR",
    "it",
    "tr",
    "pl",
    "ja",
    "zh-Hans",
    "ko",
    "ar",
    "hi",
    "id",
    "vi",
)


def match_locale(
    tag: str | None, locales: tuple[str, ...] = INTERFACE_LOCALES
) -> str | None:
    """The locale for a language tag (``pt_PT`` → ``pt-BR``), or ``None``.

    The exact locale first, then one of the same language; case and ``_`` /
    ``-`` do not matter.
    """
    wanted = (tag or "").strip().replace("_", "-").lower()
    if not wanted:
        return None
    for locale in locales:
        if locale.lower() == wanted:
            return locale
    language = wanted.split("-")[0]
    for locale in locales:
        if language_of(locale) == language:
            return locale
    return None


def language_of(locale: str) -> str:
    """The ISO 639-1 code of a locale: ``zh-Hans`` → ``zh``."""
    return locale.split("-")[0].lower()


def default_locale(settings: Settings) -> str:
    """The locale of ``INTERFACE_DEFAULT_LANGUAGE``.

    Raises:
        ValueError: Ownify has no interface in that language.
    """
    locale = match_locale(settings.interface_default_language)
    if locale is None:
        raise ValueError(
            f"INTERFACE_DEFAULT_LANGUAGE={settings.interface_default_language!r} is "
            f"not an interface language; choose one of {', '.join(INTERFACE_LOCALES)}"
        )
    return locale


def chosen_locale(row: Any) -> str | None:
    """The language the user set themselves, when Ownify still has it."""
    chosen = getattr(row, "interface_language", None)
    return chosen if chosen in INTERFACE_LOCALES else None


def followed_locale(row: Any, settings: Settings) -> str:
    """The language of a user who set none: Telegram's, else the default."""
    reported = match_locale(getattr(row, "telegram_language", None))
    return reported or default_locale(settings)


def resolve_locale(row: Any, settings: Settings) -> str:
    """The interface language of the user with this ``user_settings`` row."""
    return chosen_locale(row) or followed_locale(row, settings)
