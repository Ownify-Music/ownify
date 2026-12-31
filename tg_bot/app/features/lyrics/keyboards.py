"""The button under the question about corrected lyrics."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.callbacks import encode_replace_lyrics
from app.core.texts import plain


def replace_lyrics_keyboard(request_id: str, track_number: int) -> InlineKeyboardMarkup:
    """The one answer to "a user corrected these lyrics": replace them."""
    button = InlineKeyboardButton(
        text=plain("lyrics-replace-button"),
        callback_data=encode_replace_lyrics(request_id, track_number),
    )
    return InlineKeyboardMarkup(inline_keyboard=[[button]])
