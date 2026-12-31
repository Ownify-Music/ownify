"""Best-effort push notifications from the backend to the Telegram bot.

The :class:`TgNotifier` is the single cross-domain transport towards
``tg_bot``'s internal notify endpoint. It owns the contracted notification
envelope structure; callers supply the per-type payload. Convenience
methods (such as :meth:`TgNotifier.notify_lyrics_started`) capture the
payload shapes defined in the contract so callers never hand-assemble them;
an extension subclasses the notifier for its own types. Every payload carries the nullable Living Status Card coordinates
(``telegram_chat_id`` / ``telegram_message_id``) so the bot can edit the
card instead of sending new messages.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

import httpx

from app.core.notification_gate import NotificationGate, Way

logger = logging.getLogger(__name__)

# ``locale_of(telegram_user_id)``: the language to write to a user in
LocaleOf = Callable[[int], Awaitable[str]]


def card_track_title(request: Any) -> str | None:
    """The track title a card names for a track request; ``None`` for albums.

    A track request's card reads "Artist — Track", not the album the track
    comes from; every card notification carries this as ``track_title``.
    """
    if request is None or getattr(request, "request_type", None) != "track":
        return None
    return getattr(request, "track_title", None) or None


def with_track_title(
    payload: Mapping[str, Any], track_title: str | None
) -> dict[str, Any]:
    """``payload`` plus ``track_title`` when the request is a track request."""
    result = dict(payload)
    if track_title:
        result["track_title"] = track_title
    return result


class TgNotifier:
    """Post structured notification envelopes to the ``tg_bot`` notify endpoint."""

    _REQUEST_TIMEOUT = 10.0

    def __init__(
        self,
        base_url: str,
        internal_token: str,
        http_client: httpx.AsyncClient | None = None,
        locale_of: LocaleOf | None = None,
        gate: NotificationGate | None = None,
    ) -> None:
        """Initialize the notifier against the bot's internal server.

        Args:
            base_url: Bot base URL, e.g. ``http://tg_bot:8081``.
            internal_token: Shared secret placed into the
                ``X-Internal-Token`` header.
            http_client: Shared HTTP client; one is created when omitted.
            locale_of: The recipient's interface language, sent as
                ``locale``; without it the bot writes in English.
            gate: Which messages a person wants, and when; without it every
                message is sent.
        """
        self.base_url = base_url.rstrip("/")
        self.internal_token = internal_token
        self.locale_of = locale_of
        self.gate = gate
        # ``(person, request id, payload)`` of every message, sent or not
        self.on_message: Callable[[int, str, Mapping[str, Any]], None] | None = None
        self._http_client = http_client or httpx.AsyncClient()
        self._owns_http_client = http_client is None

    @property
    def http_client(self) -> httpx.AsyncClient:
        """The HTTP client the notifications are posted with."""
        return self._http_client

    async def __aenter__(self) -> TgNotifier:
        """Return this notifier for async context-manager usage."""
        return self

    async def __aexit__(self, *args: object) -> None:
        """Close the HTTP client when it was created by this instance."""
        await self.close()

    async def close(self) -> None:
        """Close the internally owned HTTP client."""
        if self._owns_http_client:
            await self._http_client.aclose()
            self._owns_http_client = False

    async def notify(
        self,
        *,
        telegram_user_id: int,
        notification_type: str,
        request_id: str,
        payload: Mapping[str, Any] | None = None,
        asked: bool = False,
    ) -> bool:
        """Notify a person of something, if they want it; never raise on failure.

        Args:
            telegram_user_id: Recipient Telegram id.
            notification_type: Contracted event type, e.g.
                ``lyrics_started``, ``lyrics_completed``, ``request_failed``.
            request_id: Related request UUID hex id.
            payload: Structured data rendered by the bot side.
            asked: The person started this and waits for the answer: it is
                sent whatever their settings are.

        Returns:
            ``False`` when the bot did not acknowledge with a 2xx response;
            ``True`` too for a message that is held or not wanted.
        """
        if self.on_message is not None:
            self.on_message(telegram_user_id, request_id, payload or {})
        silent = False
        if self.gate is not None:
            way = await self.gate.way(
                telegram_user_id,
                notification_type,
                request_id,
                payload or {},
                asked=asked,
            )
            if way in (Way.HELD, Way.LEFT_OUT):
                logger.info(
                    "notification %s: type=%s request=%s",
                    way,
                    notification_type,
                    request_id,
                )
                return True
            silent = way is Way.SILENT
        return await self.deliver(
            telegram_user_id=telegram_user_id,
            notification_type=notification_type,
            request_id=request_id,
            payload=payload,
            silent=silent,
        )

    async def deliver(
        self,
        *,
        telegram_user_id: int,
        notification_type: str,
        request_id: str,
        payload: Mapping[str, Any] | None = None,
        silent: bool = False,
    ) -> bool:
        """Post one envelope to the bot, whatever the person's settings are."""
        envelope: dict[str, Any] = {
            "type": notification_type,
            "request_id": request_id,
            "telegram_user_id": telegram_user_id,
            "payload": dict(payload) if payload else {},
        }
        if silent:
            envelope["silent"] = True
        if self.locale_of is not None:
            envelope["locale"] = await self.locale_of(telegram_user_id)

        try:
            response = await self._http_client.post(
                f"{self.base_url}/internal/notify",
                json=envelope,
                headers={"X-Internal-Token": self.internal_token},
                timeout=self._REQUEST_TIMEOUT,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            logger.warning(
                "notification %s for user %s rejected: HTTP %d (%s)",
                notification_type,
                telegram_user_id,
                error.response.status_code,
                error.response.text[:200],
            )
            return False
        except (httpx.TimeoutException, httpx.RequestError) as error:
            logger.warning(
                "notification %s for user %s not delivered: %s",
                notification_type,
                telegram_user_id,
                error,
            )
            return False

        logger.info(
            "notification delivered: type=%s request=%s status=%d",
            notification_type,
            request_id,
            response.status_code,
        )
        return True

    async def notify_lyrics_started(
        self,
        *,
        telegram_user_id: int,
        request_id: str,
        artist_name: str | None,
        album_name: str | None,
        total_tracks: int,
        telegram_chat_id: int | None = None,
        telegram_message_id: int | None = None,
        track_title: str | None = None,
    ) -> bool:
        """Deliver the contracted ``lyrics_started`` envelope.

        Args:
            telegram_user_id: Recipient Telegram id.
            request_id: Related request UUID hex id.
            artist_name: Artist display name.
            album_name: Album display name.
            total_tracks: Number of tracks the pipeline will process.
            telegram_chat_id: Living Status Card chat id, when known.
            telegram_message_id: Living Status Card message id, when known.

        Returns:
            ``True`` when the bot acknowledged the notification.
        """
        return await self.notify(
            telegram_user_id=telegram_user_id,
            notification_type="lyrics_started",
            request_id=request_id,
            payload=with_track_title(
                {
                    "artist_name": artist_name,
                    "album_name": album_name,
                    "total_tracks": total_tracks,
                    "telegram_chat_id": telegram_chat_id,
                    "telegram_message_id": telegram_message_id,
                },
                track_title,
            ),
        )

    async def notify_lyrics_track_retried(
        self,
        *,
        telegram_user_id: int,
        request_id: str,
        artist_name: str | None,
        album_name: str | None,
        track_number: int,
        track_title: str | None,
        lyrics_status: str,
        telegram_chat_id: int | None = None,
        telegram_message_id: int | None = None,
    ) -> bool:
        """Deliver the contracted ``lyrics_track_retried`` envelope.

        Sent when a single-track retry run finishes. The album-wide
        ``lyrics_completed`` summary would be misleading for a one-track
        re-run, so the payload names the retried track and its resulting
        ``lyrics_status`` instead. ``retranslate`` is always ``True`` — the
        event exists only for user-requested retries — and the card
        coordinates let the bot edit the Living Status Card (keyboard
        removed) rather than post a new message.

        Args:
            telegram_user_id: Recipient Telegram id.
            request_id: Related request UUID hex id.
            artist_name: Artist display name.
            album_name: Album display name.
            track_number: 1-based number of the retried track.
            track_title: Title of the retried track.
            lyrics_status: The track's lyrics status after the retry.
            telegram_chat_id: Living Status Card chat id, when known.
            telegram_message_id: Living Status Card message id, when known.

        Returns:
            ``True`` when the bot acknowledged the notification.
        """
        return await self.notify(
            telegram_user_id=telegram_user_id,
            notification_type="lyrics_track_retried",
            request_id=request_id,
            payload={
                "artist_name": artist_name,
                "album_name": album_name,
                "track_number": track_number,
                "track_title": track_title,
                "lyrics_status": lyrics_status,
                "retranslate": True,
                "telegram_chat_id": telegram_chat_id,
                "telegram_message_id": telegram_message_id,
            },
        )
