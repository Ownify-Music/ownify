"""What a user sees when a handler's work is refused or fails.

A refusal of the backend, or an unexpected error, becomes what the user sees:
a message for a command (:func:`explained`), an alert for a tap
(:func:`alerted`). An edit that only shows what happened may fail
(:func:`quietly`).
"""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message

from app.core.backend_client import BackendError
from app.core.messages import (
    alert_something_wrong,
    alert_text,
    msg_unexpected_error,
    render_backend_error,
)

logger = logging.getLogger(__name__)

Render = Callable[[BackendError], str]


@asynccontextmanager
async def explained(
    message: Message, render: Render = render_backend_error
) -> AsyncIterator[None]:
    """Answer ``message`` with why the block did not come to its end."""
    try:
        yield
    except BackendError as error:
        await message.answer(render(error))
    except Exception:
        logger.exception("unhandled error in the answer to a message")
        await message.answer(msg_unexpected_error())


@asynccontextmanager
async def alerted(
    callback: CallbackQuery, render: Render = render_backend_error
) -> AsyncIterator[None]:
    """Tell in an alert why the block did not come to its end.

    Telegram takes one answer for each tap and does not wait long for it: the
    block gives its own last, and one that comes too late is only logged.
    """
    try:
        yield
    except BackendError as error:
        text = alert_text(render(error))
    except Exception:
        logger.exception("unhandled error in the answer to a tap")
        text = alert_something_wrong()
    else:
        return
    await quietly(callback.answer, text, show_alert=True)


async def quietly(
    call: Callable[..., Awaitable[Any]], *args: Any, **options: Any
) -> None:
    """A call of Telegram that may come too late or change nothing.

    For edits that only show what happened: an old message cannot be edited,
    and one that already looks so is "not modified".
    """
    try:
        await call(*args, **options)
    except TelegramAPIError as error:
        logger.info("Telegram did not take it: %s", error)
    except Exception:
        logger.warning("unexpected error in a call of Telegram", exc_info=True)
