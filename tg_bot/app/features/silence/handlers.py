"""The two buttons under the question about long silence."""

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from app.core.answers import quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.callbacks import decode_silence
from app.core.messages import (
    alert_invalid_selection,
    alert_something_wrong,
    render_backend_error,
)
from app.core.texts import plain, t
from app.features.silence.messages import msg_trimmed, silence_keyboard, with_last_part

logger = logging.getLogger(__name__)

router = Router(name="silence")

# a tap on a button that is tried again: the tracks are as they were
_WORTH_ANOTHER_TRY = frozenset({"album_busy", "trim_failed"})


@router.callback_query(F.data.startswith("sil:"))
async def on_silence(callback: CallbackQuery, backend_client: BackendClient) -> None:
    """Trim or leave; the question becomes the answer."""
    found = decode_silence(callback.data or "")
    message = callback.message
    if found is None or not isinstance(message, Message):
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    step, request_id = found
    user = callback.from_user.id
    # the answer to a tap cannot wait for the work, which may take a minute
    await callback.answer(plain("silence-working") if step == "trim" else None)
    keyboard: InlineKeyboardMarkup | None = None
    try:
        if step == "trim":
            answer = msg_trimmed(await backend_client.trim_silence(request_id, user))
        else:
            await backend_client.leave_silence(request_id, user)
            answer = t("silence-left")
    except BackendError as error:
        answer = render_backend_error(error)
        if error.code in _WORTH_ANOTHER_TRY:
            keyboard = silence_keyboard(request_id)
    except Exception:
        logger.exception("unhandled error in a tap on long silence")
        answer, keyboard = alert_something_wrong(), silence_keyboard(request_id)
    # which tracks it was about stays; the question or an old answer goes
    about = message.html_text.rsplit("\n\n", 1)[0]
    text = with_last_part(about, answer)
    await quietly(message.edit_text, text, reply_markup=keyboard)
