"""The core's answer to a message or button no other handler takes.

Registered last, after every extension: a message gets a pointer to
``/help``; a button of a message the bot no longer understands is answered
so its spinner stops.
"""

from aiogram import Router
from aiogram.types import CallbackQuery, Message

from app.core.messages import msg_unknown_message
from app.core.texts import plain

router = Router(name="fallback")


@router.message()
async def on_unknown_message(message: Message) -> None:
    """Point the user to ``/help``."""
    await message.answer(msg_unknown_message())


@router.callback_query()
async def on_unknown_button(callback: CallbackQuery) -> None:
    """Stop the spinner of a button nothing handles."""
    await callback.answer(plain("button-expired-alert"), show_alert=True)
