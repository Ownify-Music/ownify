"""Allowlist authentication middleware for every bot update."""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import InlineQuery, TelegramObject, Update

from app.core.access import AccessList

logger = logging.getLogger(__name__)


def unwrap(event: TelegramObject) -> TelegramObject:
    """The message, tap or query inside an ``Update``."""
    if isinstance(event, Update):
        try:
            return event.event
        except Exception:
            return event
    return event


def extract_user(event: TelegramObject) -> Any | None:
    """Who caused the update; ``None`` for one without a user."""
    return getattr(unwrap(event), "from_user", None)


class AuthMiddleware(BaseMiddleware):
    """Rejects updates from people without access.

    With nobody named in ``.env`` nobody can invite anybody either (a WARNING
    is logged once at startup). The one thing a stranger may do is open an
    invitation in a private chat. An update without a user (e.g. a
    message sent on behalf of a chat) is dropped — the check fails closed.
    Inline queries from strangers are answered with an EMPTY result list
    (best-effort, via the `Bot` instance in middleware data) before the
    update is dropped — strangers get a clean "no results" UI instead of
    a spinning loader, and no catalog data leaks.
    """

    def __init__(self, access: AccessList) -> None:
        self._access = access
        if not access.names_anybody:
            logger.warning(
                "TELEGRAM_ALLOWED_USER_IDS is empty: the bot ignores every update"
            )

    @staticmethod
    async def _answer_empty_inline(event: TelegramObject, data: dict[str, Any]) -> None:
        inline = unwrap(event)
        if not isinstance(inline, InlineQuery):
            return
        bot = data.get("bot")
        if bot is None:
            return
        try:
            await bot.answer_inline_query(
                inline_query_id=inline.id, results=[], is_personal=True
            )
        except Exception:
            logger.warning("failed to answer a stranger's inline query")

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = extract_user(event)
        if user is None:
            logger.debug("update without a user dropped")
            return None
        if await self._access.allows(user.id) or self._access.may_try(
            unwrap(event), user.id
        ):
            return await handler(event, data)

        await self._answer_empty_inline(event, data)
        return None
