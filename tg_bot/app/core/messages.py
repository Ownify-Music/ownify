"""Shared message templates, and the helpers that fit texts to Telegram's limits."""

import html
import logging
import re
from collections.abc import Mapping, Sequence
from typing import Any

from app.core.backend_client import BackendError
from app.core.formatting import money, number
from app.core.problems import problem_text
from app.core.texts import Html, catalogs, plain, t

logger = logging.getLogger(__name__)


#: Telegram rejects message texts over 4096 characters; keep a safety margin.
MESSAGE_TEXT_LIMIT = 4000
#: Telegram limit for a callback-query answer (toast / alert) text.
ALERT_TEXT_LIMIT = 200
#: Names an answer lists of what an action failed on.
FAILED_TITLES_SHOWN = 5
_TAG = re.compile(r"<[^>]+>")
_ELLIPSIS = "…"


def esc(text: Any) -> str:
    """Escape a value for HTML parse mode; ``None`` renders as empty text.

    Zero and other falsy values keep their text (a track count of 0 is
    shown as "0", not dropped).
    """
    return html.escape("" if text is None else str(text))


def name_or_unknown(name: Any) -> str:
    """The name of an artist, an album or a track; a word for a missing one."""
    return str(name or plain("unknown"))


def lyrics_status_label(status: Any) -> Html:
    """What became of a track's lyrics; a status without a text as it is."""
    code = str(status or "")
    if code and catalogs().has(f"lyrics-status-{code}"):
        return t(f"lyrics-status-{code}")
    return Html(esc(code)) if code else t("lyrics-unknown")


def check_name(name: Any, row: Mapping[str, Any]) -> Html:
    """The name of a check: its ``label``, or the text for it.

    ``row`` is what the backend sent; a check of a module (``extension``) has
    its text there.
    """
    if row.get("label"):
        return Html(esc(row["label"]))
    text_id = f"check-{name}"
    if row.get("extension"):
        text_id = f"{row['extension']}-{text_id}"
    return t(text_id) if catalogs().has(text_id) else Html(esc(name))


def msg_estimate(estimate: Mapping[str, Any], tracks: int) -> str:
    """What the translation of ``tracks`` is likely to take, in round numbers."""
    tokens = max(round(estimate["tokens"] * tracks, -2), 100)
    text = t("usage-estimate", tokens=number(int(tokens)))
    cost = estimate["cost_usd"]
    return text if cost is None else f"{text} · {money(cost * tracks)}"


def msg_quality_line(quality: Any, lossy: bool = False) -> str | None:
    """The format of a request's files (``🎧 FLAC 24/96``); ``None`` without one.

    Lossy files get a warning instead (``⚠️ Lossy format: Opus 160``).
    """
    if lossy:
        if not quality:
            return t("lossy-format-unknown")
        return t("lossy-format", format=str(quality))
    if not quality:
        return None
    return f"🎧 {esc(quality)}"


def msg_failed_titles(text: str, failed: Sequence[Any]) -> str:
    """A warning with the first files an action failed on; ``text`` takes them."""
    titles = ", ".join(str(title) for title in failed[:FAILED_TITLES_SHOWN])
    return f"⚠️ {t(text, titles=titles)}"


def card_subject(payload: Any) -> str:
    """What a card names after the artist: the requested track, else the album."""
    return name_or_unknown(payload.get("track_title") or payload.get("album_name"))


def shorten(text: Any, limit: int) -> str:
    """Cut a plain value (BEFORE escaping) to ``limit`` characters with ``…``."""
    value = str(text or "")
    if len(value) <= limit:
        return value
    return value[: max(limit - 1, 0)].rstrip() + _ELLIPSIS


def alert_text(text: str) -> str:
    """Turn an HTML template into a callback-answer text.

    Callback answers are plain text (no parse mode) limited to 200
    characters: tags are dropped, entities decoded, and the result shortened.
    """
    return shorten(html.unescape(_TAG.sub("", text)), ALERT_TEXT_LIMIT)


def fit_message(text: str, limit: int = MESSAGE_TEXT_LIMIT) -> str:
    """Cut an HTML message on line boundaries so Telegram accepts it.

    Templates never open a tag on one line and close it on another, so
    dropping whole trailing lines keeps the markup balanced. A final ``…``
    line marks the cut. Long single values must be shortened by the template
    (:func:`shorten`) — a line is never split.
    """
    if len(text) <= limit:
        return text
    budget = limit - len(_ELLIPSIS) - 1
    kept: list[str] = []
    size = 0
    for line in text.split("\n"):
        extra = len(line) + (1 if kept else 0)
        if size + extra > budget:
            break
        kept.append(line)
        size += extra
    return "\n".join([*kept, _ELLIPSIS])


def msg_start() -> str:
    return t("start-text")


def msg_help() -> str:
    return t("help-text")


def msg_unknown_message() -> str:
    """The core's answer to a message no handler takes."""
    return t("unknown-message")


def msg_backend_down() -> str:
    return t("backend-down")


def msg_unexpected_error() -> str:
    return t("unexpected-error")


def alert_invalid_selection() -> str:
    """The answer to a button whose data cannot be read."""
    return plain("invalid-selection-alert")


def alert_something_wrong() -> str:
    """The answer to a tap that failed unexpectedly."""
    return plain("something-wrong-alert")


def render_backend_error(exc: BackendError) -> str:
    """Why the backend refused: the text of its problem code."""
    if exc.status_code is None:
        return msg_backend_down()
    if exc.status_code == 401:
        logger.error("backend internal token mismatch: %s", exc.detail)
    elif exc.status_code == 429:
        logger.warning("backend rate limit hit: %s", exc.detail)
    return f"⚠️ {problem_text(exc.code, exc.params, exc.detail)}"


def failure_text(source: Mapping[str, Any], limit: int) -> Html:
    """Why a request failed (HTML), from its ``error_code`` or its ``error``.

    Requests of older versions have only the English ``error``, cut to
    ``limit`` characters.
    """
    if source.get("error_code"):
        return problem_text(
            source["error_code"], source.get("error_params"), source.get("error")
        )
    return Html(esc(shorten(source.get("error") or plain("unknown-error"), limit)))
