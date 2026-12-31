"""Launch feature keyboard: the `WebAppInfo` Mini App launch button."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.core.texts import plain


def build_launch_keyboard(url: str) -> InlineKeyboardMarkup:
    """Build a one-row inline keyboard with the Mini App launch button.

    The `web_app` button works only in private chats (a Telegram API
    constraint); Telegram opens its embedded browser at `url`.
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=plain("library-open-button"),
                    web_app=WebAppInfo(url=url),
                )
            ]
        ]
    )
