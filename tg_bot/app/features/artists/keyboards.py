"""The buttons of the artist card: the library, the modules', similar artists."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.callbacks import encode_artist
from app.core.keyboards import build_library_button, rows_that_fit
from app.core.messages import shorten

SIMILAR_SHOWN = 6
NAME_LIMIT = 30


def _similar(item: Mapping[str, Any]) -> InlineKeyboardButton:
    name = str(item["name"])
    if item.get("library_id"):
        name = f"💿 {name}"
    return InlineKeyboardButton(
        text=shorten(name, NAME_LIMIT), callback_data=encode_artist(mbid=item["mbid"])
    )


def build_artist_keyboard(
    profile: Mapping[str, Any],
    mini_app_url: str = "",
    module_rows: Iterable[Sequence[InlineKeyboardButton]] = (),
) -> InlineKeyboardMarkup | None:
    """`[ 📚 Open in library ]`, the modules' rows, similar artists two in a row."""
    rows: list[list[InlineKeyboardButton]] = []
    library = build_library_button(mini_app_url, "artist", profile.get("library_id"))
    if library is not None:
        rows.append([library])
    rows.extend(rows_that_fit(module_rows))
    similar = [_similar(item) for item in (profile.get("similar") or [])]
    similar = similar[:SIMILAR_SHOWN]
    rows.extend(similar[i : i + 2] for i in range(0, len(similar), 2))
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None
