"""`/start al_…` and `/start req_…`: the card of something that was shared."""

import logging

from aiogram import F, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message

from app.config import Settings
from app.core.answers import explained, quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.messages import (
    alert_something_wrong,
    alert_text,
    render_backend_error,
)
from app.core.sharing import ALBUM_PAYLOAD, REQUEST_PAYLOAD
from app.core.texts import t
from app.features.sharing.card import REQUEST_PREFIX, shared_card

logger = logging.getLogger(__name__)

router = Router(name="sharing")


@router.message(
    CommandStart(
        deep_link=True, magic=F.args.startswith((ALBUM_PAYLOAD, REQUEST_PAYLOAD))
    )
)
async def on_shared(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
    settings: Settings,
) -> None:
    """Show what the link leads to."""
    payload = command.args or ""
    async with explained(message):
        shared = await backend_client.get_shared(payload)
        text, markup = shared_card(shared, payload, settings.mini_app_url)
        await message.answer(text, reply_markup=markup)


@router.callback_query(F.data.startswith(REQUEST_PREFIX))
async def on_request_shared(
    callback: CallbackQuery, backend_client: BackendClient
) -> None:
    """Ask for the release; the message becomes the card of the request."""
    payload = (callback.data or "").removeprefix(REQUEST_PREFIX)
    card = callback.message if isinstance(callback.message, Message) else None
    before = card.html_text if card is not None else ""
    buttons = card.reply_markup if card is not None else None
    # first: the notifications of the request edit the same message
    if card is not None:
        await quietly(card.edit_text, text=t("shared-requested"))
    try:
        await backend_client.request_shared(
            payload,
            telegram_user_id=callback.from_user.id,
            telegram_chat_id=card.chat.id if card is not None else None,
            telegram_message_id=card.message_id if card is not None else None,
        )
    except BackendError as error:
        alert = alert_text(render_backend_error(error))
    except Exception:
        logger.exception("unhandled error in a request for a shared release")
        alert = alert_something_wrong()
    else:
        await callback.answer()
        return
    if card is not None:
        await quietly(card.edit_text, text=before, reply_markup=buttons)
    await callback.answer(alert, show_alert=True)
