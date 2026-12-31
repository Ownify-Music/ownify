"""Keyboards of the core's notifications: the buttons of the final card."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.callbacks import encode_artist, encode_translate
from app.core.texts import plain


def build_translate_keyboard(request_id: str, tracks: int) -> InlineKeyboardMarkup:
    """`[ 🌐 Translate (N tracks) ]` for a final card with untranslated lyrics."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=plain("translate-tracks-button", count=tracks),
                    callback_data=encode_translate(request_id),
                )
            ]
        ]
    )


def build_artist_button(request_id: str) -> InlineKeyboardButton:
    """`[ 🎤 About the artist ]` for the first summary of a request."""
    return InlineKeyboardButton(
        text=plain("artist-button"), callback_data=encode_artist(request_id=request_id)
    )
