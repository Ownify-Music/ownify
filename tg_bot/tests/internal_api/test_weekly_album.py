"""The album of the week: a silent message that opens the album."""

import asyncio
from typing import Any

from tests.contract import check_notification

from app.internal_api.delivery import Delivery
from app.internal_api.envelope import NotifyEnvelope
from app.internal_api.messages import core_kinds

PAYLOAD = {
    "artist_name": "Кино",
    "album_name": "Группа <крови>",
    "year": 1988,
    "album_id": "al/1",
}


class _Bot:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def send_message(self, **message: Any) -> None:
        self.sent.append(message)


def _deliver(payload: dict[str, Any], mini_app_url: str) -> dict[str, Any]:
    check_notification("weekly_album", payload)
    bot = _Bot()
    envelope = NotifyEnvelope(
        type="weekly_album",
        request_id="weekly:2026-W52",
        telegram_user_id=42,
        payload=payload,
    )
    kind = core_kinds(mini_app_url=mini_app_url)["weekly_album"]
    asyncio.run(Delivery(bot, None).send(envelope, kind))  # type: ignore[arg-type]
    [message] = bot.sent
    return message


def test_it_comes_without_a_sound_and_opens_the_album() -> None:
    message = _deliver(PAYLOAD, "https://music.example/")

    assert message["disable_notification"] is True
    assert message["text"].split("\n") == [
        "📅 Album of the week",
        "<b>Кино — Группа &lt;крови&gt;</b> (1988)",
        "Maybe it’s time to listen to it?",
    ]
    [[button]] = message["reply_markup"].inline_keyboard
    assert button.web_app.url == "https://music.example/library/album/al%2F1"


def test_without_a_year_and_without_a_mini_app() -> None:
    message = _deliver({**PAYLOAD, "year": None}, "")

    assert "</b>\n" in message["text"]
    assert "reply_markup" not in message
