"""Messages with a sign-in code: the code leaves the chat when it is worthless.

Kept in memory: after a restart of the bot an old message stays as it is, and
its code has at most a few minutes left.
"""

import asyncio
import contextlib

from aiogram.types import Message

from app.core.answers import quietly
from app.core.texts import t


class ShownCodes:
    """Knows the one message with a code that each person may have."""

    def __init__(self) -> None:
        self._over: dict[int, asyncio.Event] = {}
        self._tasks: set[asyncio.Task[None]] = set()

    def show(self, telegram_user_id: int, message: Message, seconds: float) -> None:
        """Hide the code of ``message`` in ``seconds``, or once it is used.

        A new code replaces the one before, so that one is hidden at once.
        """
        self.used(telegram_user_id)
        over = self._over[telegram_user_id] = asyncio.Event()
        # the task writes in the language that is set now
        task = asyncio.create_task(self._hide(over, message, seconds))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def used(self, telegram_user_id: int) -> None:
        """Somebody signed in for this person: their last code is used up."""
        over = self._over.pop(telegram_user_id, None)
        if over is not None:
            over.set()

    async def _hide(
        self, over: asyncio.Event, message: Message, seconds: float
    ) -> None:
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(over.wait(), seconds)
        await quietly(message.edit_text, t("device-code-gone"))
