"""Texts and buttons of an invitation."""

from datetime import datetime

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.core.formatting import short_date
from app.core.sharing import share_url
from app.core.texts import plain, t

REVOKE_PREFIX = "revoke:"


def msg_invitation(link: str, expires_at: datetime) -> str:
    return t("invitation-text", link=link, date=short_date(expires_at))


def invitation_keyboard(link: str, invitation_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=plain("share-button"), url=share_url(link, plain("invitation-share"))
    )
    builder.button(
        text=plain("revoke-button"), callback_data=f"{REVOKE_PREFIX}{invitation_id}"
    )
    return builder.adjust(2).as_markup()
