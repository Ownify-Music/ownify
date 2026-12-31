"""Translations the model gave before, shared by all users.

The key is a hash of everything the answer depends on: the system prompt
(language, mode, rules), the user message (the lyrics), the model and the
answer's limit. The value is the model's raw answer that passed the checks,
so joining it with the times and romanizing it run anew on a hit. Rows have
no end; ``LLM_CACHE_ENABLED=false`` switches the cache off.

A database error is logged and the model is asked as if there were no cache.
"""

from __future__ import annotations

import hashlib
import json
import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import repository

logger = logging.getLogger(__name__)


def request_key(
    system_prompt: str, user_message: str, model: str, max_tokens: int
) -> str:
    """The hash an answer is stored under."""
    parts = json.dumps([system_prompt, user_message, model, max_tokens])
    return hashlib.sha256(parts.encode()).hexdigest()


class TranslationCache:
    """The table ``llm_cache``."""

    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], *, enabled: bool = True
    ) -> None:
        self._session_factory = session_factory
        self._enabled = enabled

    async def find(self, key: str) -> str | None:
        """The accepted answer to a request, or ``None``."""
        if not self._enabled:
            return None
        try:
            async with self._session_factory() as session:
                return await repository.get_cached_translation(session, key)
        except SQLAlchemyError:
            logger.warning("translation cache: could not be read", exc_info=True)
            return None

    async def store(self, key: str, *, model: str, answer: str) -> None:
        """Remember an accepted answer."""
        if not self._enabled:
            return
        try:
            async with self._session_factory() as session:
                await repository.save_cached_translation(
                    session, key, model=model, answer=answer
                )
        except SQLAlchemyError:
            logger.warning("translation cache: could not be written", exc_info=True)

    async def clear(self) -> int:
        """Forget everything; how many rows there were."""
        async with self._session_factory() as session:
            return await repository.clear_cached_translations(session)
