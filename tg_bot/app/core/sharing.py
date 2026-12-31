"""Links to an album or a finished request, for the other people of the server.

A link opens the bot with ``/start al_<album>`` or ``req_<request>``; people
without access get nothing from it. While only one person uses the server,
nothing offers to share.
"""

import logging
from urllib.parse import urlencode

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardButton

from app.core.access import AccessList
from app.core.texts import plain

logger = logging.getLogger(__name__)

ALBUM_PAYLOAD, REQUEST_PAYLOAD = "al_", "req_"


def bot_link(username: str | None, payload: str) -> str:
    return f"https://t.me/{username}?start={payload}"


def share_url(link: str, text: str) -> str:
    """Opens Telegram's own choice of a chat to send ``link`` to."""
    return f"https://t.me/share/url?{urlencode({'url': link, 'text': text})}"


async def share_button(
    bot: Bot, access: AccessList | None, payload: str, text: str
) -> InlineKeyboardButton | None:
    """`[ Share ]`; ``None`` when there is nobody to share with."""
    if access is None or not await access.several():
        return None
    try:
        username = (await bot.me()).username
    except TelegramAPIError:  # the message matters more than its button
        logger.warning("the bot's name is unknown: nothing to share", exc_info=True)
        return None
    return InlineKeyboardButton(
        text=plain("share-button"), url=share_url(bot_link(username, payload), text)
    )
