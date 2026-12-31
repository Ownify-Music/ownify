"""Delivering a notification: its card is edited, or a message is sent."""

import asyncio
import logging
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardMarkup, ReplyParameters

from app.core.access import AccessList
from app.core.backend_client import BackendClient, BackendError
from app.core.messages import fit_message
from app.core.remote_extensions import RemoteContainers
from app.core.texts import known_locale, use_locale
from app.internal_api.card_buttons import (
    final_markup,
    reply_markup_for,
    translate_markup,
)
from app.internal_api.card_editing import (
    CARD_EDIT_ATTEMPTS,
    CardLocks,
    EditOutcome,
    try_edit_card,
)
from app.internal_api.envelope import NotifyEnvelope
from app.internal_api.kinds import NotificationKind
from app.internal_api.messages import to_int
from app.internal_api.progress import ProgressDebouncer

logger = logging.getLogger(__name__)

# How long a shutdown waits for notifications that are still being sent.
DELIVERY_DRAIN_SECONDS = 10.0


class Delivery:
    """Sends the notifications of all requests through one bot.

    The notifications of one request go one after another
    (:class:`CardLocks`). A progress stream is thinned out by ``debouncer``
    and dropped for good once its message can neither be edited nor sent
    (``dead_streams``). ``remotes`` and ``access`` add the buttons of the
    modules' containers and `[ Share ]` to a final summary.
    """

    def __init__(
        self,
        bot: Bot,
        backend_client: BackendClient,
        *,
        debouncer: ProgressDebouncer | None = None,
        remotes: RemoteContainers | None = None,
        access: AccessList | None = None,
    ) -> None:
        self._bot = bot
        self._backend = backend_client
        self._remotes = remotes
        self._access = access
        self.debouncer = debouncer
        self.card_locks = CardLocks()
        self.dead_streams: set[str] = set()

    async def deliver(self, envelope: NotifyEnvelope, kind: NotificationKind) -> None:
        """Send it after those before it, in the language of its recipient."""
        async with self.card_locks.hold(envelope.request_id):
            with use_locale(known_locale(envelope.locale)):
                await self.send(envelope, kind)
            if kind.terminal:
                self._forget_progress(envelope.request_id)

    async def send(self, envelope: NotifyEnvelope, kind: NotificationKind) -> None:
        """Render and deliver a notification (best-effort, never raises).

        Runs as a fire-and-forget task, so any error — a template crash on an
        odd payload, a bad chat id — is logged here with the notification type
        and request id instead of vanishing as "Task exception was never
        retrieved".
        """
        try:
            await self._render_and_send(envelope, kind)
        except Exception:
            logger.exception(
                "notification delivery crashed (type=%s, request_id=%s)",
                envelope.type,
                envelope.request_id,
            )

    async def _render_and_send(
        self, envelope: NotifyEnvelope, kind: NotificationKind
    ) -> None:
        """Render the notification, cap its length, and route it to the user."""
        text = fit_message(kind.render(envelope.payload))
        if kind.progress and self._drops_progress(envelope):
            return
        if kind.standalone:
            markup = reply_markup_for(envelope, kind)
            await self._send_message(envelope, text, markup, silent=kind.silent)
            return
        card = envelope.card()
        if kind.rerun or envelope.payload.get("retranslate"):
            await self._send_rerun(envelope, kind, text, card)
        elif card is not None:
            markup = await self._final_markup(envelope, kind)
            await self._send_to_card(envelope, kind, text, card, markup)
        elif kind.question or kind.opens_card:
            # A question needs its buttons, and the answer's notifications need
            # a card: the message becomes the request's card (a request made
            # outside the chat, or one asked about after a report). A request's
            # first message opens its card the same way.
            markup = reply_markup_for(envelope, kind)
            await self._send_new_card(envelope, text, envelope.telegram_user_id, markup)
        elif kind.progress:
            logger.debug(
                "progress sample without card coordinates dropped (request_id=%s)",
                envelope.request_id,
            )
        else:
            # A final message keeps its Translate or Retry button; any other
            # direct message is not a card, so it has nothing to cancel.
            markup = (
                await self._final_markup(envelope, kind)
                if kind.terminal
                else translate_markup(envelope, kind)
            )
            await self._send_message(envelope, text, markup, silent=kind.silent)

    async def _final_markup(
        self, envelope: NotifyEnvelope, kind: NotificationKind
    ) -> InlineKeyboardMarkup | None:
        return await final_markup(
            self._bot, self._backend, envelope, kind, self._remotes, self._access
        )

    # ─── Progress ─────────────────────────────────────────────────────────────

    def _drops_progress(self, envelope: NotifyEnvelope) -> bool:
        """Whether an incoming progress sample should be ignored."""
        if envelope.request_id in self.dead_streams:
            logger.debug(
                "progress sample dropped, stream dead (request_id=%s)",
                envelope.request_id,
            )
            return True
        if self.debouncer is None:
            return False
        percent = to_int(envelope.payload.get("percent"))
        final = bool(envelope.payload.get("final"))
        if self.debouncer.should_edit(envelope.request_id, percent, final):
            return False
        logger.debug(
            "progress sample gated by debouncer (request_id=%s, percent=%d)",
            envelope.request_id,
            percent,
        )
        return True

    def _forget_progress(self, request_id: str) -> None:
        """Drop the progress state of a request that has ended."""
        if self.debouncer is not None:
            self.debouncer.forget(request_id)
        self.dead_streams.discard(request_id)

    def _mark_progress_dead(self, request_id: str) -> None:
        """Give a progress stream up after a failed fallback send."""
        self.dead_streams.add(request_id)
        if self.debouncer is not None:
            self.debouncer.forget(request_id)
        logger.warning("progress stream marked dead (request_id=%s)", request_id)

    # ─── Cards ────────────────────────────────────────────────────────────────

    async def _send_rerun(
        self,
        envelope: NotifyEnvelope,
        kind: NotificationKind,
        text: str,
        card: tuple[int, int] | None,
    ) -> None:
        """A message of its own, and the finished card says the same."""
        await self._send_message(envelope, text, translate_markup(envelope, kind))
        if card is not None:
            await try_edit_card(self._bot, *card, text, None, retry_rate_limit=False)

    async def _send_to_card(
        self,
        envelope: NotifyEnvelope,
        kind: NotificationKind,
        text: str,
        card: tuple[int, int],
        reply_markup: InlineKeyboardMarkup | None,
    ) -> None:
        """Edit the living status card; send a new card only when it is gone.

        A rate-limited or otherwise failed edit never sends a second card: that
        would leave the old one behind with a live Cancel button.
        """
        outcome = await try_edit_card(
            self._bot, *card, text, reply_markup, retry_rate_limit=not kind.progress
        )
        if outcome is EditOutcome.RATE_LIMITED:
            _log_rate_limited(envelope, kind.progress)
        if outcome is not EditOutcome.CARD_GONE:
            return
        chat_id, _message_id = card
        delivered = await self._send_new_card(envelope, text, chat_id, reply_markup)
        if kind.progress and not delivered:
            self._mark_progress_dead(envelope.request_id)

    async def _send_new_card(
        self,
        envelope: NotifyEnvelope,
        text: str,
        chat_id: int,
        reply_markup: InlineKeyboardMarkup | None,
    ) -> bool:
        """Send a new card into ``chat_id`` and register it for the request.

        Used when the old card is gone (the new card carries the same keyboard,
        so the Cancel button keeps working) and for a question that arrives
        without a card. Returns ``True`` when the message was delivered.
        """
        sound = {"disable_notification": True} if envelope.silent else {}
        try:
            sent = await self._bot.send_message(
                chat_id=chat_id, text=text, reply_markup=reply_markup, **sound
            )
        except TelegramAPIError as error:
            logger.warning(
                "fallback send failed (type=%s, request_id=%s, user=%d): %s",
                envelope.type,
                envelope.request_id,
                envelope.telegram_user_id,
                error,
            )
            return False
        except Exception:
            logger.exception(
                "fallback send crashed (type=%s, request_id=%s, user=%d)",
                envelope.type,
                envelope.request_id,
                envelope.telegram_user_id,
            )
            return False
        try:
            await self._backend.update_telegram_message(
                envelope.request_id, sent.chat.id, sent.message_id
            )
            logger.debug(
                "card re-registered (request_id=%s, message=%d)",
                envelope.request_id,
                sent.message_id,
            )
        except BackendError as error:
            logger.warning(
                "card re-registration failed (request_id=%s): %s",
                envelope.request_id,
                error.detail,
            )
        return True

    # ─── Messages ─────────────────────────────────────────────────────────────

    async def _send_message(
        self,
        envelope: NotifyEnvelope,
        text: str,
        reply_markup: InlineKeyboardMarkup | None = None,
        *,
        silent: bool = False,
    ) -> None:
        """Deliver a notification as a new message when no card exists."""
        try:
            extra: dict[str, Any] = {}
            if reply_markup is not None:
                extra["reply_markup"] = reply_markup
            if silent or envelope.silent:
                extra["disable_notification"] = True
            answered = envelope.payload.get("reply_to_message_id")
            if isinstance(answered, int):
                # the card may have been deleted meanwhile
                extra["reply_parameters"] = ReplyParameters(
                    message_id=answered, allow_sending_without_reply=True
                )
            await self._bot.send_message(
                chat_id=envelope.telegram_user_id, text=text, **extra
            )
        except TelegramAPIError as error:
            logger.warning(
                "telegram rejected notification (type=%s, request_id=%s, user=%d): %s",
                envelope.type,
                envelope.request_id,
                envelope.telegram_user_id,
                error,
            )
        except Exception:
            logger.exception(
                "failed to deliver notification (type=%s, request_id=%s, user=%d)",
                envelope.type,
                envelope.request_id,
                envelope.telegram_user_id,
            )


def _log_rate_limited(envelope: NotifyEnvelope, is_progress: bool) -> None:
    """Log a card update abandoned because Telegram kept rate-limiting."""
    if is_progress:
        logger.debug(
            "rate-limited progress sample dropped (request_id=%s)", envelope.request_id
        )
        return
    logger.error(
        "card update given up after %d rate-limited attempts (type=%s, request_id=%s)",
        CARD_EDIT_ATTEMPTS,
        envelope.type,
        envelope.request_id,
    )


async def drain_deliveries(tasks: set[asyncio.Task[None]], timeout: float) -> None:
    """Wait for in-flight notification deliveries; cancel the stragglers.

    Called on server shutdown, while the bot session is still open, so a
    notification accepted with 202 just before a stop is still sent.
    """
    pending = set(tasks)
    if not pending:
        return
    logger.info("waiting for %d notification delivery(ies)", len(pending))
    _done, still_pending = await asyncio.wait(pending, timeout=timeout)
    for task in still_pending:
        task.cancel()
    if still_pending:
        logger.warning(
            "%d notification delivery(ies) cancelled at shutdown", len(still_pending)
        )
        await asyncio.gather(*still_pending, return_exceptions=True)
