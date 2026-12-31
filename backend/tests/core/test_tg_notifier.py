"""Unit tests for the Telegram bot notification client."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

import httpx
import pytest

from app.core.tg_notifier import TgNotifier

_REQUEST_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"


@asynccontextmanager
async def _make_notifier(
    handler: Callable[[httpx.Request], httpx.Response],
    *,
    internal_token: str = "shared-secret",
    base_url: str = "http://tg_bot:8081/",
) -> AsyncIterator[
    tuple[TgNotifier, list[tuple[httpx.Request, dict[str, Any] | None]]]
]:
    """Build a notifier wired to an in-memory transport that records exchanges."""
    exchanges: list[tuple[httpx.Request, dict[str, Any] | None]] = []

    def recording_handler(request: httpx.Request) -> httpx.Response:
        body: dict[str, Any] | None = None
        if request.content:
            try:
                body = json.loads(request.content)
            except ValueError:
                body = None
        exchanges.append((request, body))
        return handler(request)

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(recording_handler)
    ) as http_client:
        notifier = TgNotifier(
            base_url=base_url,
            internal_token=internal_token,
            http_client=http_client,
        )
        yield notifier, exchanges


_ENVELOPE_KEYS = {"type", "request_id", "telegram_user_id", "payload"}


@pytest.mark.asyncio
async def test_notify_posts_contract_envelope_with_internal_token() -> None:
    """The envelope matches the internal API exactly, including the auth header."""

    async with _make_notifier(
        lambda request: httpx.Response(202, json={"status": "queued"})
    ) as (
        notifier,
        exchanges,
    ):
        result = await notifier.notify(
            telegram_user_id=123456789,
            notification_type="lyrics_completed",
            request_id=_REQUEST_ID,
            payload={
                "artist_name": "Radiohead",
                "album_name": "OK Computer",
                "total_tracks": 12,
                "translated_tracks": 12,
                "not_found_tracks": 0,
                "failed_tracks": 0,
                "status": "completed",
            },
        )

    assert result is True
    request, body = exchanges[0]
    assert str(request.url) == "http://tg_bot:8081/internal/notify"
    assert request.method == "POST"
    assert request.headers["X-Internal-Token"] == "shared-secret"
    assert body is not None
    assert set(body.keys()) == _ENVELOPE_KEYS
    assert body["type"] == "lyrics_completed"
    assert body["request_id"] == "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"
    assert body["telegram_user_id"] == 123456789
    assert body["payload"]["artist_name"] == "Radiohead"


@pytest.mark.asyncio
async def test_the_envelope_names_the_recipients_language() -> None:
    async def locale_of(telegram_user_id: int) -> str:
        return {7: "ru"}.get(telegram_user_id, "en")

    async with _make_notifier(lambda request: httpx.Response(202)) as (
        notifier,
        exchanges,
    ):
        notifier.locale_of = locale_of
        for user in (7, 8):
            await notifier.notify(
                telegram_user_id=user,
                notification_type="lyrics_completed",
                request_id=_REQUEST_ID,
            )

    bodies = [body for _request, body in exchanges]
    assert [body["locale"] for body in bodies if body] == ["ru", "en"]


@pytest.mark.asyncio
async def test_notify_lyrics_track_retried_payload_shape() -> None:
    """The per-track retry envelope names the track, its outcome and the card."""
    async with _make_notifier(lambda request: httpx.Response(202)) as (
        notifier,
        exchanges,
    ):
        result = await notifier.notify_lyrics_track_retried(
            telegram_user_id=123456789,
            request_id=_REQUEST_ID,
            artist_name="Radiohead",
            album_name="OK Computer",
            track_number=3,
            track_title="Submarine",
            lyrics_status="translated_low_quality",
            telegram_chat_id=555,
            telegram_message_id=777,
        )

    assert result is True
    _, body = exchanges[0]
    assert body is not None
    assert body["type"] == "lyrics_track_retried"
    assert body["request_id"] == _REQUEST_ID
    assert body["telegram_user_id"] == 123456789
    assert body["payload"] == {
        "artist_name": "Radiohead",
        "album_name": "OK Computer",
        "track_number": 3,
        "track_title": "Submarine",
        "lyrics_status": "translated_low_quality",
        "retranslate": True,
        "telegram_chat_id": 555,
        "telegram_message_id": 777,
    }


@pytest.mark.asyncio
async def test_notify_lyrics_track_retried_without_card_coordinates() -> None:
    """A request without a card sends null coordinates for a plain message."""

    async with _make_notifier(lambda request: httpx.Response(202)) as (
        notifier,
        exchanges,
    ):
        result = await notifier.notify_lyrics_track_retried(
            telegram_user_id=1,
            request_id="abc",
            artist_name=None,
            album_name=None,
            track_number=1,
            track_title="Airbag",
            lyrics_status="not_found",
        )

    assert result is True
    _, body = exchanges[0]
    assert body is not None
    payload = body["payload"]
    assert payload["telegram_chat_id"] is None
    assert payload["telegram_message_id"] is None
    assert payload["retranslate"] is True
    assert payload["lyrics_status"] == "not_found"


@pytest.mark.asyncio
async def test_notify_lyrics_track_retried_is_best_effort() -> None:
    """An unreachable bot degrades to ``False`` instead of raising."""

    def unreachable(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route to host")

    async with _make_notifier(unreachable) as (notifier, _):
        result = await notifier.notify_lyrics_track_retried(
            telegram_user_id=1,
            request_id="abc",
            artist_name="A",
            album_name="B",
            track_number=2,
            track_title="Track",
            lyrics_status="translated",
        )

    assert result is False


@pytest.mark.asyncio
async def test_notify_missing_payload_is_sent_as_empty_object() -> None:
    """An omitted payload normalises to an empty JSON object in the envelope."""

    async with _make_notifier(lambda request: httpx.Response(202)) as (
        notifier,
        exchanges,
    ):
        result = await notifier.notify(
            telegram_user_id=1,
            notification_type="lyrics_started",
            request_id="abc",
        )

    assert result is True
    _, body = exchanges[0]
    assert body == {
        "type": "lyrics_started",
        "request_id": "abc",
        "telegram_user_id": 1,
        "payload": {},
    }


@pytest.mark.asyncio
async def test_notify_base_url_trailing_slash_produces_clean_target() -> None:
    """Trailing slashes on the configured host must not double up in the path."""

    async with _make_notifier(lambda request: httpx.Response(202)) as (
        notifier,
        exchanges,
    ):
        await notifier.notify(
            telegram_user_id=1,
            notification_type="request_failed",
            request_id="abc",
            payload={"error": "boom"},
        )

    assert str(exchanges[0][0].url) == "http://tg_bot:8081/internal/notify"


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [401, 403, 404, 500, 502])
async def test_notify_http_errors_are_logged_not_raised(status_code: int) -> None:
    """Any non-2xx acknowledgement degrades to ``False`` without raising."""

    async with _make_notifier(
        lambda request: httpx.Response(status_code, text="error")
    ) as (notifier, _):
        result = await notifier.notify(
            telegram_user_id=1,
            notification_type="lyrics_started",
            request_id="abc",
            payload={"artist_name": "A", "album_name": "B"},
        )

    assert result is False


@pytest.mark.asyncio
async def test_notify_connect_error_is_best_effort() -> None:
    """The bot being unreachable never propagates exceptions to callers."""

    def unreachable(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route to host")

    async with _make_notifier(unreachable) as (notifier, _):
        result = await notifier.notify(
            telegram_user_id=1,
            notification_type="lyrics_started",
            request_id="abc",
        )

    assert result is False


@pytest.mark.asyncio
async def test_notify_timeout_is_best_effort() -> None:
    """Slow bot responses are dropped silently per delivery semantics."""

    def too_slow(request: httpx.Request) -> httpx.Response:
        raise httpx.WriteTimeout("bot stalled")

    async with _make_notifier(too_slow) as (notifier, _):
        result = await notifier.notify(
            telegram_user_id=1,
            notification_type="lyrics_started",
            request_id="abc",
        )

    assert result is False
