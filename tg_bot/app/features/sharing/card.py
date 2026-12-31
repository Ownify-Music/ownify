"""The card of a shared release."""

from collections.abc import Mapping
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.keyboards import build_library_button
from app.core.messages import esc, msg_quality_line, name_or_unknown
from app.core.texts import plain, t

REQUEST_PREFIX = "shared:"


def shared_card(
    shared: Mapping[str, Any], payload: str, mini_app_url: str
) -> tuple[str, InlineKeyboardMarkup | None]:
    """Names and format, and what can be done: open it, or ask for it again."""
    title = shared.get("track_title") or shared.get("album_name")
    names = f"{name_or_unknown(shared.get('artist_name'))} — {name_or_unknown(title)}"
    lines = [f"🎵 <b>{esc(names)}</b>"]
    if shared.get("track_title") and shared.get("album_name"):
        lines.append(f"💿 {esc(shared['album_name'])}")
    if quality := msg_quality_line(shared.get("quality")):
        lines.append(quality)
    buttons = [build_library_button(mini_app_url, "album", shared.get("album_id"))]
    if not shared.get("album_id"):
        lines += ["", t("shared-gone")]
    if shared.get("can_request"):
        buttons.append(
            InlineKeyboardButton(
                text=plain("shared-request-button"),
                callback_data=f"{REQUEST_PREFIX}{payload}",
            )
        )
    rows = [[button] for button in buttons if button is not None]
    return "\n".join(lines), InlineKeyboardMarkup(
        inline_keyboard=rows
    ) if rows else None
