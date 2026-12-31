"""The question about long silence and its answers."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.core.callbacks import encode_silence
from app.core.formatting import duration
from app.core.messages import (
    MESSAGE_TEXT_LIMIT,
    esc,
    fit_message,
    msg_failed_titles,
    name_or_unknown,
)
from app.core.texts import plain, t


def render_silence_found(payload: Mapping[str, Any]) -> str:
    """Render ``silence_found``: which tracks, how much silence, what now."""
    names = [
        str(name)
        for name in (payload.get("artist_name"), payload.get("album_name"))
        if name
    ]
    lines = [
        f"✂️ <b>{t('silence-title')}</b>",
        esc(" — ".join(names) or name_or_unknown(None)),
    ]
    tracks = payload.get("tracks") or []
    for track in tracks:
        lines += ["", f"<b>{esc(name_or_unknown(track.get('title')))}</b>"]
        for key, text in (
            ("leading_ms", "silence-at-start"),
            ("trailing_ms", "silence-at-end"),
        ):
            seconds = int(track.get(key) or 0) / 1000
            if seconds >= 1:
                lines.append(t(text, length=duration(seconds)))
    if (more := int(payload.get("count") or 0) - len(tracks)) > 0:
        lines += ["", t("and-more", count=more)]
    question = t("silence-question")
    return with_last_part("\n".join(lines), question)


def with_last_part(about: str, last: str) -> str:
    """The text with a paragraph that is never cut off."""
    room = MESSAGE_TEXT_LIMIT - len(last) - 2
    return f"{fit_message(about, room)}\n\n{last}"


def silence_keyboard(
    request_id: str, _payload: Mapping[str, Any] | None = None
) -> InlineKeyboardMarkup:
    """``[ Trim ] [ Leave ]``."""
    builder = InlineKeyboardBuilder()
    for step, text in (
        ("trim", "silence-trim-button"),
        ("leave", "silence-leave-button"),
    ):
        builder.button(text=plain(text), callback_data=encode_silence(step, request_id))
    return builder.adjust(2).as_markup()


def msg_trimmed(result: Mapping[str, Any]) -> str:
    """What came of it."""
    length = duration(int(result.get("removed_ms") or 0) / 1000)
    lines = [f"✅ {t('silence-trimmed', length=length)}"]
    failed: Sequence[Any] = result.get("failed") or []
    if failed:
        lines.append(msg_failed_titles("silence-failed", failed))
    return "\n".join(lines)
