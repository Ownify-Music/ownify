"""The language each update is answered in.

The backend knows a user's language (their own choice, else what Telegram
reports); the bot reports the ``language_code`` of an update and keeps the
answer for a few minutes.
"""

import logging
import time
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.core.backend_client import BackendClient, BackendError
from app.core.middlewares.auth import extract_user
from app.core.texts import known_locale, match_locale, use_locale

logger = logging.getLogger(__name__)

CACHE_SECONDS = 300.0


class LocaleCache:
    """The locale of each user, as the backend answered it last."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        # user id → (language code of Telegram, locale, time of the answer)
        self._entries: dict[int, tuple[str | None, str, float]] = {}
        # called with (user id, locale) for a locale other than the last one
        self.on_change: Callable[[int, str], None] | None = None

    def get(self, user_id: int, language_code: str | None) -> str | None:
        """The fresh locale of a user whose Telegram still reports this code."""
        code, locale, since = self._entries.get(user_id, (None, "", 0.0))
        if not locale or code != language_code:
            return None
        return locale if self._clock() - since < CACHE_SECONDS else None

    def store(self, user_id: int, language_code: str | None, locale: str) -> None:
        _code, last, _since = self._entries.get(user_id, (None, "", 0.0))
        self._entries[user_id] = (language_code, locale, self._clock())
        if locale != last and self.on_change is not None:
            self.on_change(user_id, locale)

    def refresh(self, user_id: int, locale: str | None) -> None:
        """Take over a newer locale of a user the bot has talked to."""
        entry = self._entries.get(user_id)
        if entry is not None and locale:
            self.store(user_id, entry[0], locale)

    def refresh_from(self, user_id: int, settings: Mapping[str, Any]) -> None:
        """Take over the language an answer of ``/settings`` carries."""
        values = settings.get("values") or {}
        self.refresh(user_id, values.get("interface_language"))


class LocaleMiddleware(BaseMiddleware):
    """Run the handler with the texts in the user's language."""

    def __init__(self, cache: LocaleCache) -> None:
        self._cache = cache

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        locale = await self._locale_of(event, data.get("backend_client"))
        with use_locale(known_locale(locale)):
            return await handler(event, data)

    async def _locale_of(
        self, event: TelegramObject, backend_client: BackendClient | None
    ) -> str | None:
        user = extract_user(event)
        if user is None:
            return None
        cached = self._cache.get(user.id, user.language_code)
        if cached is not None:
            return cached
        if backend_client is not None:
            try:
                locale = await backend_client.report_language(
                    user.id,
                    user.language_code,
                    name=user.full_name,
                    username=user.username,
                )
            except BackendError as error:
                # not cached: the backend is asked again with the next update
                logger.warning(
                    "language of user %s unknown: %s",
                    user.id,
                    error.detail or "the backend does not answer",
                )
                locale = ""
            if locale:
                self._cache.store(user.id, user.language_code, locale)
                return locale
        return match_locale(user.language_code)
