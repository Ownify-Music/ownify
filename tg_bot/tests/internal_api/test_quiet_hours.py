"""Messages without a sound, and the summary after the quiet hours."""

import asyncio
from typing import Any

from tests.contract import check_notification

from app.internal_api.delivery import Delivery
from app.internal_api.envelope import NotifyEnvelope
from app.internal_api.messages import notification_kinds

_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"


class _Bot:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def send_message(self, **message: Any) -> None:
        self.sent.append(message)


def _deliver(kind: str, payload: dict[str, Any], **envelope: Any) -> dict[str, Any]:
    check_notification(kind, payload)
    bot = _Bot()
    message = NotifyEnvelope(
        type=kind, request_id=_ID, telegram_user_id=42, payload=payload, **envelope
    )
    asyncio.run(
        Delivery(bot, None).send(message, notification_kinds()[kind])  # type: ignore[arg-type]
    )
    [sent] = bot.sent
    return sent


def test_the_envelope_asks_for_silence() -> None:
    payload = {"free_bytes": 1, "total_bytes": 2}

    assert _deliver("disk_low", payload, silent=True)["disable_notification"] is True
    assert "disable_notification" not in _deliver("disk_low", payload)


def test_the_summary_shows_the_beginning_of_each_message() -> None:
    weekly = {"artist_name": "A", "album_name": "B", "year": None, "album_id": "1"}
    failed = {
        "artist_name": "C",
        "album_name": "D",
        "track_title": None,
        "stage": "importing",
        "error": "disk <full>",
    }
    summary = {
        "messages": [
            {"type": "weekly_album", "payload": weekly},
            {"type": "request_failed", "payload": failed},
            {"type": "unknown", "payload": {}},
        ],
        "more": 3,
    }

    assert _deliver("night_summary", summary)["text"].split("\n\n") == [
        "🌙 <b>While it was quiet</b>",
        "📅 Album of the week\n<b>A — B</b>",
        "❌ Request failed at <i>importing</i>: disk &lt;full&gt;\n<b>C — D</b>",
        "…and 3 more",
    ]
