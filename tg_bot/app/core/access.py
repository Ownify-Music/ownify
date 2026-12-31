"""Who may use the bot.

The people named in ``.env`` always may. Others come by an invitation: the
backend knows them, and :class:`AccessList` remembers its answer. A stranger
makes the bot ask again, but not at every message; while the backend is
silent, its last answer counts.
"""

import asyncio
import logging
import re
import time
from collections import deque
from collections.abc import Callable, Iterable

from aiogram.enums import ChatType
from aiogram.types import Message, TelegramObject

from app.core.backend_client import BackendClient, BackendError

logger = logging.getLogger(__name__)

# how long an answer of the backend counts, and for an unknown person
FRESH_SECONDS = 60.0
ASK_AGAIN_SECONDS = 10.0

INVITATION_PAYLOAD = "inv_"
_INVITED = re.compile(rf"/start(?:@\w+)? {INVITATION_PAYLOAD}[\w-]{{16,60}}")
# a stranger may try this many links in this time
TRIES = 5
TRIES_SECONDS = 600.0
# strangers whose tries are remembered at once
MAX_STRANGERS = 1000


class AccessList:
    """The people of ``.env`` and those the backend answered last."""

    def __init__(
        self,
        named: Iterable[int],
        backend_client: BackendClient | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._named = frozenset(named)
        self._users: frozenset[int] = frozenset()
        self._admins: frozenset[int] = frozenset()
        self.backend_client = backend_client
        self._clock = clock
        self._asked: float | None = None
        self._one_at_a_time = asyncio.Lock()
        self._tries: dict[int, deque[float]] = {}

    @property
    def names_anybody(self) -> bool:
        return bool(self._named)

    async def allows(self, user_id: int) -> bool:
        """Whether the bot answers this person."""
        if user_id in self._named:
            return True
        known = user_id in self._users
        await self._refresh(FRESH_SECONDS if known else ASK_AGAIN_SECONDS)
        return user_id in self._users

    async def several(self) -> bool:
        """Whether more than one person uses the server."""
        await self._refresh(FRESH_SECONDS)
        return len(self._named | self._users) > 1

    async def is_admin(self, user_id: int) -> bool:
        """Whether to show this person what only administrators can do.

        The backend checks every such action again.
        """
        await self._refresh(FRESH_SECONDS)
        return user_id in self._admins

    def admit(self, user_id: int) -> None:
        """Somebody accepted an invitation a moment ago."""
        self._users |= {user_id}

    async def _refresh(self, max_age: float) -> None:
        if self.backend_client is None or self._fresh(max_age):
            return
        async with self._one_at_a_time:
            if self._fresh(max_age):
                return  # another update asked meanwhile
            self._asked = self._clock()
            try:
                self._users, self._admins = await self.backend_client.get_access()
            except BackendError as error:
                logger.warning(
                    "the list of people is not refreshed: %s",
                    error.detail or "the backend does not answer",
                )

    def _fresh(self, max_age: float) -> bool:
        return self._asked is not None and self._clock() - self._asked < max_age

    def may_try(self, event: TelegramObject, user_id: int) -> bool:
        """Whether a stranger's update is an invitation worth a look."""
        if (
            not isinstance(event, Message)
            or event.chat.type != ChatType.PRIVATE
            or not _INVITED.fullmatch((event.text or "").strip())
        ):
            return False
        now = self._clock()
        if user_id not in self._tries and len(self._tries) >= MAX_STRANGERS:
            self._tries.pop(next(iter(self._tries)))
        tries = self._tries.setdefault(user_id, deque(maxlen=TRIES))
        if len(tries) == TRIES and now - tries[0] < TRIES_SECONDS:
            return False
        tries.append(now)
        return True
