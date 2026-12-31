"""`/clearcache lyrics` and `/clearcache translations`.

Not in the command menu: a tool for the server's owner. The backend refuses
everybody else.
"""

import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from app.core.answers import quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.identity import require_user_id
from app.core.messages import msg_unexpected_error, render_backend_error
from app.features.caches.messages import (
    CACHES,
    CALLBACK_PREFIX,
    keyboard,
    msg_choose,
    msg_cleared,
)

logger = logging.getLogger(__name__)

router = Router(name="caches")


@router.message(Command("clearcache"))
async def on_clearcache(
    message: Message, command: CommandObject, backend_client: BackendClient
) -> None:
    """Empty the named cache, or explain both."""
    name = (command.args or "").strip().lower()
    if name not in CACHES:
        await message.answer(msg_choose(), reply_markup=keyboard())
        return
    await message.answer(await _clear(name, require_user_id(message), backend_client))


@router.callback_query(F.data.startswith(CALLBACK_PREFIX))
async def on_clearcache_button(
    callback: CallbackQuery, backend_client: BackendClient
) -> None:
    """Empty the cache of the button."""
    name = (callback.data or "").removeprefix(CALLBACK_PREFIX)
    if name in CACHES and isinstance(callback.message, Message):
        text = await _clear(name, callback.from_user.id, backend_client)
        await quietly(callback.message.edit_text, text=text)
    await callback.answer()


async def _clear(name: str, user_id: int, backend_client: BackendClient) -> str:
    try:
        return msg_cleared(await backend_client.clear_cache(name, user_id))
    except BackendError as exc:
        return render_backend_error(exc)
    except Exception:
        logger.exception("unhandled error in /clearcache")
        return msg_unexpected_error()
