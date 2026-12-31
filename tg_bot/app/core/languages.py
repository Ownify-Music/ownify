"""Languages the lyrics can be translated into, as the bot's buttons offer them.

The languages of the interface, by their ISO 639-1 codes: the same codes the
backend's language detector returns, so a track already in the chosen language
is recognised and skipped. The backend accepts any other code as well
(`/settings language xx`).
"""

from collections.abc import Mapping
from typing import Any

from app.core.formatting import language_name

# code → flag; Arabic is spoken in too many countries to have one
FLAGS: dict[str, str] = {
    "en": "🇬🇧",
    "ru": "🇷🇺",
    "uk": "🇺🇦",
    "es": "🇪🇸",
    "de": "🇩🇪",
    "fr": "🇫🇷",
    "pt": "🇧🇷",
    "it": "🇮🇹",
    "tr": "🇹🇷",
    "pl": "🇵🇱",
    "ja": "🇯🇵",
    "zh": "🇨🇳",
    "ko": "🇰🇷",
    "ar": "",
    "hi": "🇮🇳",
    "id": "🇮🇩",
    "vi": "🇻🇳",
}
LYRICS_LANGUAGES: tuple[str, ...] = tuple(FLAGS)


def language_label(code: str) -> str:
    """``de`` → ``🇩🇪 German`` in the user's language."""
    name = language_name(code)
    # CLDR writes the names in lower case where the language does
    name = name[:1].upper() + name[1:]
    flag = FLAGS.get(code, "")
    return f"{flag} {name}" if flag else name


def offered_languages(settings: Mapping[str, Any]) -> list[str]:
    """The languages to pick from, the likely ones first.

    The user's lyrics language, those they asked for lately, the language of
    the interface, then the rest by name. A language outside the list stays
    in it when the user has chosen it.
    """
    values = settings.get("values") or {}
    interface = str(values.get("interface_language") or "").split("-")[0]
    likely = [
        values.get("target_language"),
        *(settings.get("recent_languages") or []),
        interface,
    ]
    rest = sorted(LYRICS_LANGUAGES, key=lambda code: language_name(code).casefold())
    return list(dict.fromkeys(str(code) for code in (*likely, *rest) if code))
