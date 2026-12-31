"""Launch feature handlers: the `/library` command and the deep-link entry.

Both answer with the button that opens the Mini App at ``MINI_APP_URL``.
"""

import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.config import Settings
from app.features.launch.keyboards import build_launch_keyboard
from app.features.launch.messages import (
    msg_library_open,
    msg_mini_app_not_configured,
)

logger = logging.getLogger(__name__)

router = Router(name="launch")

DEEP_LINK_PAYLOAD = "library"


async def reply_launch(message: Message, settings: Settings) -> None:
    """Reply with the launch keyboard, or the not-configured hint."""
    url = settings.mini_app_url.strip()
    if not url:
        await message.answer(msg_mini_app_not_configured())
        return
    await message.answer(msg_library_open(), reply_markup=build_launch_keyboard(url))


@router.message(Command("library"))
async def cmd_library(message: Message, settings: Settings) -> None:
    """Handle `/library` — open the Mini App."""
    await reply_launch(message, settings)


@router.message(CommandStart(deep_link=True, magic=F.args == DEEP_LINK_PAYLOAD))
async def on_start_library(message: Message, settings: Settings) -> None:
    """Handle `/start library` — the shareable deep-link entry point.

    The filter matches only the `library` payload: any other `/start …` is
    left to the welcome handler of the start router (registered after this
    one).
    """
    await reply_launch(message, settings)
