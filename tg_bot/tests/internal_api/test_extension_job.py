"""The end of a container's action: an answer to the card it was started from."""

import asyncio
from typing import Any

from tests.contract import check_notification

from app.internal_api.delivery import Delivery
from app.internal_api.envelope import NotifyEnvelope
from app.internal_api.messages import core_kinds

PAYLOAD = {
    "extension": "demo",
    "title": "Demo",
    "state": "done",
    "message": "1 < 2",
    "error_code": None,
    "open_path": "/demo?job=1",
    "reply_to_message_id": 77,
}


class _Bot:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def send_message(self, **message: Any) -> None:
        self.sent.append(message)


def _deliver(url: str = "https://music.example/", **changes: Any) -> dict[str, Any]:
    payload = {**PAYLOAD, **changes}
    check_notification("extension_job_finished", payload)
    bot = _Bot()
    envelope = NotifyEnvelope(
        type="extension_job_finished",
        request_id="job:1",
        telegram_user_id=42,
        payload=payload,
    )
    kind = core_kinds(mini_app_url=url)["extension_job_finished"]
    asyncio.run(Delivery(bot, None).send(envelope, kind))  # type: ignore[arg-type]
    [message] = bot.sent
    return message


def test_the_result_answers_the_card_and_opens_its_page() -> None:
    message = _deliver()

    assert message["text"] == "🧩 <b>Demo</b>\n1 &lt; 2"
    assert message["reply_parameters"].message_id == 77
    assert message["reply_parameters"].allow_sending_without_reply is True
    [[button]] = message["reply_markup"].inline_keyboard
    assert button.web_app.url == "https://music.example/demo?job=1"


def test_without_a_card_a_page_or_a_mini_app() -> None:
    assert "reply_parameters" not in _deliver(reply_to_message_id=None)
    assert "reply_markup" not in _deliver(open_path=None)
    assert "reply_markup" not in _deliver(url="")


def test_a_failure_says_why() -> None:
    told = _deliver(state="failed", message=None, error_code="extension_timeout")
    assert told["text"].startswith("⚠️ <b>Demo</b>\nThe module took too long")

    refused = _deliver(state="failed", message="No", error_code="extension_refused")
    assert refused["text"] == "⚠️ <b>Demo</b>\nNo"


def test_a_long_text_full_of_signs_still_fits() -> None:
    text = _deliver(message="&" * 3500)["text"]

    assert "&amp;&amp;" in text
    assert len(text) <= 4096
