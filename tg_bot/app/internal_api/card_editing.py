"""Editing the living card of a request, one delivery at a time."""

import asyncio
import enum
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from aiogram import Bot
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest,
    TelegramRetryAfter,
)
from aiogram.types import InlineKeyboardMarkup

logger = logging.getLogger(__name__)

_BENIGN_EDIT_ERROR = "message is not modified"
# The card itself is gone or frozen: only then is a new card sent instead.
_CARD_GONE_ERRORS = ("message to edit not found", "message can't be edited")
# Rate-limited edits of non-progress notifications are retried this often,
# waiting at most MAX_RETRY_AFTER_SECONDS each time (Telegram's retry_after).
CARD_EDIT_ATTEMPTS = 3
MAX_RETRY_AFTER_SECONDS = 60.0


class EditOutcome(enum.Enum):
    """Result of trying to edit a living status card."""

    DONE = "done"  # edited, or a benign "message is not modified"
    RATE_LIMITED = "rate_limited"  # Telegram kept answering RetryAfter
    CARD_GONE = "card_gone"  # the card message no longer exists / is frozen
    FAILED = "failed"  # any other error — a new card would fail the same way


class CardLocks:
    """Per-request ``asyncio.Lock`` registry that never grows unbounded.

    An entry exists only while a delivery holds or waits for it; the last
    one out removes it.
    """

    def __init__(self) -> None:
        self._entries: dict[str, tuple[asyncio.Lock, list[int]]] = {}

    @asynccontextmanager
    async def hold(self, request_id: str) -> AsyncIterator[None]:
        """Serialize card deliveries of one request for the block's duration."""
        lock, users = self._entries.setdefault(request_id, (asyncio.Lock(), [0]))
        users[0] += 1
        try:
            async with lock:
                yield
        finally:
            users[0] -= 1
            if users[0] == 0:
                self._entries.pop(request_id, None)

    def __len__(self) -> int:
        return len(self._entries)


async def _edit_card_once(
    bot: Bot,
    chat_id: int,
    message_id: int,
    text: str,
    reply_markup: InlineKeyboardMarkup | None,
) -> tuple[EditOutcome, float]:
    """One edit attempt; the float is Telegram's ``retry_after`` when limited."""
    try:
        await bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            reply_markup=reply_markup,
        )
        return EditOutcome.DONE, 0.0
    except TelegramRetryAfter as error:
        return EditOutcome.RATE_LIMITED, float(error.retry_after)
    except TelegramBadRequest as error:
        message = str(error)
        if _BENIGN_EDIT_ERROR in message:
            logger.debug("benign card edit no-op (chat=%d): %s", chat_id, error)
            return EditOutcome.DONE, 0.0
        if any(gone in message for gone in _CARD_GONE_ERRORS):
            logger.info(
                "card gone (chat=%d, message=%d): %s", chat_id, message_id, error
            )
            return EditOutcome.CARD_GONE, 0.0
        logger.warning("card edit rejected (chat=%d): %s", chat_id, error)
        return EditOutcome.FAILED, 0.0
    except TelegramAPIError as error:
        logger.warning("card edit failed (chat=%d): %s", chat_id, error)
        return EditOutcome.FAILED, 0.0
    except Exception:
        logger.exception("card edit crashed (chat=%d)", chat_id)
        return EditOutcome.FAILED, 0.0


async def try_edit_card(
    bot: Bot,
    chat_id: int,
    message_id: int,
    text: str,
    reply_markup: InlineKeyboardMarkup | None,
    *,
    retry_rate_limit: bool = True,
) -> EditOutcome:
    """Edit the card; on RetryAfter wait and retry unless told not to.

    Progress samples pass ``retry_rate_limit=False``: a rate-limited sample
    is simply dropped — the next one carries a newer percent anyway, and
    sleeping would hold the request's card lock. Other notifications are
    retried up to ``CARD_EDIT_ATTEMPTS`` times (each wait capped at
    ``MAX_RETRY_AFTER_SECONDS``); the per-request lock keeps them ordered.
    """
    attempts = CARD_EDIT_ATTEMPTS if retry_rate_limit else 1
    for attempt in range(1, attempts + 1):
        outcome, retry_after = await _edit_card_once(
            bot, chat_id, message_id, text, reply_markup
        )
        if outcome is not EditOutcome.RATE_LIMITED or attempt == attempts:
            return outcome
        wait = min(max(retry_after, 0.0), MAX_RETRY_AFTER_SECONDS)
        logger.warning(
            "card edit rate-limited, retrying in %.1fs (chat=%d, attempt %d/%d)",
            wait,
            chat_id,
            attempt,
            attempts,
        )
        await asyncio.sleep(wait)
    return EditOutcome.RATE_LIMITED
