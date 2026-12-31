"""The text of the artist card."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from app.core.formatting import language_name
from app.core.messages import esc, name_or_unknown, shorten
from app.core.texts import Html, current_locale, plain, t

#: Longest biography on a card; the article is one tap away.
BIOGRAPHY_LIMIT = 700
#: A shorter piece than this says too little: the text is cut inside a sentence.
_LEAST = 200
_SENTENCE_END = re.compile(r"[.!?…](?=\s)|[。！？।؟]")


def first_sentences(text: str, limit: int = BIOGRAPHY_LIMIT) -> str:
    """``text`` cut after the last whole sentence that fits."""
    if len(text) <= limit:
        return text
    ends = [found.end() for found in _SENTENCE_END.finditer(text[:limit])]
    if ends and ends[-1] >= _LEAST:
        return text[: ends[-1]].rstrip()
    words = text[:limit].rpartition(" ")[0].rstrip()
    # a language without spaces, or one endless word
    return f"{words}…" if len(words) >= _LEAST else shorten(text, limit)


def _biography(biography: Mapping[str, Any]) -> list[str]:
    """The text, and where it comes from."""
    language = str(biography.get("language") or "")
    source = f'<a href="{esc(biography.get("url"))}">Wikipedia</a>'
    if language and language != current_locale().split("-")[0]:
        source += f" ({esc(language_name(language))})"
    return [
        "",
        esc(first_sentences(str(biography["text"]))),
        f"{source} · {esc(biography.get('license'))}",
    ]


def msg_artist(profile: Mapping[str, Any]) -> str:
    """The card; what is not known about the artist is left out."""
    lines = [f"🎤 <b>{esc(name_or_unknown(profile.get('name')))}</b>"]
    genres = profile.get("genres") or []
    if genres:
        lines.append(f"<i>{esc(' · '.join(genres))}</i>")
    albums = int(profile.get("albums_in_library") or 0)
    if albums:
        lines.append(t("artist-albums", count=albums))
    biography = profile.get("biography")
    if biography:
        lines.extend(_biography(biography))
    if not genres and not biography:
        lines.extend(["", t("artist-unknown")])
    if profile.get("similar"):
        lines.extend(["", f"<b>{t('artist-similar')}</b>"])
    return "\n".join(lines)


def msg_looking_up() -> str:
    return t("artist-looking-up")


def msg_artist_usage() -> str:
    return t(
        "command-usage",
        usage=Html(f"<code>/artist {esc(plain('artist-usage-name'))}</code>"),
        example=Html("<code>/artist Kino</code>"),
    )
