"""Handlers for the `/start` and `/help` commands."""

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.core.access import AccessList
from app.core.messages import msg_help, msg_start
from app.core.texts import t
from app.extensions import BotRegistry

router = Router(name="start")


def _with_paragraphs(text: str, message_ids: list[str]) -> str:
    """``text`` followed by the extensions' messages, each a paragraph."""
    return "\n\n".join([text, *(t(message_id) for message_id in message_ids)])


@router.message(CommandStart())
async def on_start(message: Message, extensions: BotRegistry | None = None) -> None:
    """Reply with the welcome message (plus the extensions' texts)."""
    message_ids = extensions.start_lines if extensions is not None else []
    await message.answer(_with_paragraphs(msg_start(), message_ids))


@router.message(Command("help"))
async def on_help(
    message: Message,
    extensions: BotRegistry | None = None,
    access: AccessList | None = None,
) -> None:
    """Reply with the commands help (plus the extensions' texts)."""
    message_ids = list(extensions.help_lines) if extensions is not None else []
    user = message.from_user
    if access is not None and user is not None and await access.is_admin(user.id):
        message_ids += ["help-invite", "help-doctor"]
    await message.answer(_with_paragraphs(msg_help(), message_ids))
