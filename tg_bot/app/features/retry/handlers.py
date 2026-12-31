"""`[ 🔁 Retry ]` under a failed request, on its card and in `/status`.

The tapped message becomes the card of the new attempt: it is changed before
the backend is called, because the first notifications of the attempt edit
the same message.
"""

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from app.core.answers import quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.callbacks import decode_retry
from app.core.messages import (
    alert_invalid_selection,
    alert_something_wrong,
    alert_text,
    render_backend_error,
)
from app.core.texts import t

logger = logging.getLogger(__name__)

router = Router(name="retry")

# another tap would be refused as well: the button goes
_FINAL_REFUSALS = frozenset({"not_retryable", "already_running", "request_not_found"})


@router.callback_query(F.data.startswith("retry:"))
async def on_retry(callback: CallbackQuery, backend_client: BackendClient) -> None:
    """Repeat the failed request; a refusal restores the message as an alert."""
    request_id = decode_retry(callback.data or "")
    if request_id is None:
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    card = callback.message if isinstance(callback.message, Message) else None
    before = card.html_text if card is not None else ""
    button = card.reply_markup if card is not None else None
    await _show(card, t("retry-started"))
    try:
        await backend_client.retry_request(
            request_id,
            telegram_user_id=callback.from_user.id,
            telegram_chat_id=card.chat.id if card is not None else None,
            telegram_message_id=card.message_id if card is not None else None,
        )
    except BackendError as error:
        alert = alert_text(render_backend_error(error))
        if error.code in _FINAL_REFUSALS:
            button = None
    except Exception:
        logger.exception("unhandled error in a retry tap")
        alert = alert_something_wrong()
    else:
        await callback.answer()
        return
    await _show(card, before, button)
    await callback.answer(alert, show_alert=True)


async def _show(
    card: Message | None, text: str, button: InlineKeyboardMarkup | None = None
) -> None:
    """Replace the text and the button of the card."""
    if card is not None and text:
        await quietly(card.edit_text, text, reply_markup=button)
