"""The core's notifications without a card: the scan summary, first messages."""

import asyncio
from typing import Any

from tests.contract import check_notification

from app.internal_api import messages
from app.internal_api.delivery import Delivery
from app.internal_api.envelope import NotifyEnvelope

KINDS = messages.core_kinds()


class FakeChat:
    def __init__(self, chat_id: int) -> None:
        self.id = chat_id


class FakeSent:
    def __init__(self, chat_id: int, message_id: int) -> None:
        self.chat = FakeChat(chat_id)
        self.message_id = message_id


class FakeBot:
    def __init__(self) -> None:
        self.sent: list[tuple[int, str]] = []

    async def send_message(self, chat_id: int, text: str, **kwargs: Any) -> FakeSent:
        self.sent.append((chat_id, text))
        return FakeSent(chat_id, 900 + len(self.sent))


class FakeBackend:
    def __init__(self) -> None:
        self.updates: list[tuple[str, int, int]] = []

    async def update_telegram_message(
        self, request_id: str, chat_id: int, message_id: int
    ) -> dict:
        self.updates.append((request_id, chat_id, message_id))
        return {}


def _deliver(kind: str, payload: dict[str, Any], request_id: str = "r1") -> tuple:
    check_notification(kind, payload)
    bot, backend = FakeBot(), FakeBackend()
    envelope = NotifyEnvelope(
        type=kind, request_id=request_id, telegram_user_id=42, payload=payload
    )
    asyncio.run(Delivery(bot, backend).send(envelope, KINDS[kind]))  # type: ignore[arg-type]
    return bot, backend


def test_the_scan_summary_names_the_new_folders() -> None:
    text = messages.render_library_scan_completed(
        {
            "registered": 3,
            "settling": 1,
            "albums": [
                {"artist_name": "Кино", "album_name": "Группа крови"},
                {"artist_name": "Мещера", "album_name": None},
            ],
        }
    )

    assert text.splitlines() == [
        "📚 Library scan: 3 new folders added.",
        "• Кино — Группа крови",
        "• Мещера — Single track",
        "…and 1 more",
        "🔎 Lyrics and loudness follow for each.",
        "⏳ 1 folder is still being copied — the next scan adds it.",
    ]


def test_an_empty_scan_says_so() -> None:
    text = messages.render_library_scan_completed(
        {"registered": 0, "settling": 0, "albums": []}
    )

    assert text == "📚 Library scan: nothing new."


def test_the_scan_summary_is_a_plain_message() -> None:
    bot, backend = _deliver(
        "library_scan_completed",
        {"registered": 0, "settling": 0, "albums": []},
        request_id="library:scan",
    )

    assert bot.sent == [(42, "📚 Library scan: nothing new.")]
    assert backend.updates == []


def test_lyrics_started_without_a_card_opens_one() -> None:
    bot, backend = _deliver(
        "lyrics_started",
        {
            "artist_name": "A",
            "album_name": "B",
            "total_tracks": 2,
            "telegram_chat_id": None,
            "telegram_message_id": None,
        },
    )

    assert len(bot.sent) == 1
    assert backend.updates == [("r1", 42, 901)]
