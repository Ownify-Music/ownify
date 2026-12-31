"""Unit tests for the picker of the translation language."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import Message
from tests.contract import check_response
from tests.refusals import (
    NO_REQUEST,
    NO_REQUEST_TEXT,
    RUNNING,
    RUNNING_TEXT,
    WRONG_STATE,
    WRONG_STATE_TEXT,
)

from app.core.backend_client import BackendError
from app.core.messages import (
    alert_text,
)
from app.features.retranslate.handlers import (
    on_language_pick,
)
from app.features.retranslate.keyboards import (
    build_language_picker,
)
from app.features.retranslate.messages import (
    msg_language_picker,
    msg_retranslate_started,
)

REQUEST_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"
RETRANSLATE_202 = check_response(
    "POST",
    f"/api/v1/requests/{REQUEST_ID}/retranslate",
    {"reprocessed_tracks": 4, "skipped_tracks": 8},
)


class PickerMessage:
    """Message double recording in-place edits of the picker message."""

    def __init__(self) -> None:
        self.edits: list[tuple[str, Any]] = []

    @property
    def __class__(self) -> type:
        return Message

    async def edit_text(self, text: str, reply_markup: Any = None) -> None:
        self.edits.append((text, reply_markup))


class FakeCallbackQuery:
    """Minimal callback double recording answers and its message target."""

    def __init__(self, data: str, message: Any = None) -> None:
        self.data = data
        self.from_user = SimpleNamespace(id=123)
        self.message = message
        self.answers: list[tuple[str | None, bool]] = []

    async def answer(self, text: str | None = None, show_alert: bool = False) -> None:
        self.answers.append((text, show_alert))


class StubBackendClient:
    """Backend double recording every re-translation it is asked for."""

    def __init__(self, exc: Exception | None = None) -> None:
        self.exc = exc
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def _record(self, name: str, payload: dict[str, Any]) -> None:
        self.calls.append((name, payload))
        if self.exc is not None:
            raise self.exc

    async def get_settings(self, telegram_user_id: int) -> dict[str, Any]:
        return {}

    async def retranslate_request(
        self,
        request_id: str,
        *,
        telegram_user_id: int,
        force: bool = False,
        target_language: str | None = None,
    ) -> dict[str, Any]:
        self._record(
            "retranslate_request",
            {
                "request_id": request_id,
                "telegram_user_id": telegram_user_id,
                "force": force,
                "target_language": target_language,
            },
        )
        return RETRANSLATE_202


def test_language_picker_layout() -> None:
    settings = {
        "values": {"target_language": "tr", "interface_language": "pt-BR"},
        "recent_languages": ["ja", "tr", "la"],
    }
    keyboard = build_language_picker(REQUEST_ID, settings)

    *languages, turns, force = keyboard.inline_keyboard
    assert [len(row) for row in languages] == [2, 2, 2, 2]
    first = [button for row in languages for button in row][:5]
    # the current one, the recent ones, the interface's, then by name
    assert [str(button.callback_data)[-3:] for button in first] == [
        ":tr",
        ":ja",
        ":la",
        ":pt",
        ":ar",
    ]
    assert [button.text for button in first[1:3]] == ["🇯🇵 Japanese", "Latin"]
    assert [button.callback_data for button in turns] == [f"lang:{REQUEST_ID}:p2"]
    assert force[0].text == "⚡ Force re-translate all"
    assert force[0].callback_data == f"langf:{REQUEST_ID}"
    for row in keyboard.inline_keyboard:
        for button in row:
            assert len(str(button.callback_data).encode()) <= 64


@pytest.mark.asyncio
async def test_a_turn_of_the_picker_changes_only_its_buttons() -> None:
    message = MagicMock(spec=Message)
    message.edit_reply_markup = AsyncMock()
    callback = SimpleNamespace(
        data=f"lang:{REQUEST_ID}:p2",
        message=message,
        from_user=SimpleNamespace(id=7),
        answer=AsyncMock(),
    )

    await on_language_pick(callback, StubBackendClient())  # type: ignore[arg-type]

    markup = message.edit_reply_markup.await_args.kwargs["reply_markup"]
    assert [b.text for b in markup.inline_keyboard[-2]] == ["‹", "›"]


@pytest.mark.asyncio
async def test_language_tap_translates_into_that_language() -> None:
    picker = PickerMessage()
    backend = StubBackendClient()
    callback = FakeCallbackQuery(f"lang:{REQUEST_ID}:ru", picker)
    await on_language_pick(callback, backend)  # type: ignore[arg-type]
    assert backend.calls == [
        (
            "retranslate_request",
            {
                "request_id": REQUEST_ID,
                "telegram_user_id": 123,
                "force": False,
                "target_language": "ru",
            },
        )
    ]
    assert picker.edits == [(msg_retranslate_started(REQUEST_ID, 4, 8), None)]
    assert callback.answers == [(None, False)]


@pytest.mark.asyncio
async def test_force_tap_translates_without_a_language_override() -> None:
    picker = PickerMessage()
    backend = StubBackendClient()
    callback = FakeCallbackQuery(f"langf:{REQUEST_ID}", picker)
    await on_language_pick(callback, backend)  # type: ignore[arg-type]
    assert backend.calls[0][1]["force"] is True
    assert backend.calls[0][1]["target_language"] is None


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (NO_REQUEST, NO_REQUEST_TEXT),
        (RUNNING, RUNNING_TEXT),
        (WRONG_STATE, WRONG_STATE_TEXT),
    ],
)
@pytest.mark.asyncio
async def test_language_tap_edits_the_picker_to_the_error(
    exc: BackendError, expected: str
) -> None:
    picker = PickerMessage()
    callback = FakeCallbackQuery(f"lang:{REQUEST_ID}:en", picker)
    await on_language_pick(
        callback,
        StubBackendClient(exc=exc),  # type: ignore[arg-type]
    )
    assert picker.edits == [(expected, None)]


@pytest.mark.asyncio
async def test_language_tap_without_a_message_surfaces_an_alert() -> None:
    callback = FakeCallbackQuery(f"lang:{REQUEST_ID}:de")
    await on_language_pick(callback, StubBackendClient())  # type: ignore[arg-type]
    # an alert shows no markup
    text = alert_text(msg_retranslate_started(REQUEST_ID, 4, 8))
    assert "<code>" not in text
    assert callback.answers == [(text, True)]


@pytest.mark.parametrize("data", ["lang:nothex:ru", "langf:", "lang:abc:ru"])
@pytest.mark.asyncio
async def test_invalid_picker_payload_never_calls_the_backend(data: str) -> None:
    backend = StubBackendClient()
    picker = PickerMessage()
    callback = FakeCallbackQuery(data, picker)
    await on_language_pick(callback, backend)  # type: ignore[arg-type]
    assert backend.calls == []
    assert picker.edits == []
    assert callback.answers == [("Invalid selection", True)]


@pytest.mark.asyncio
async def test_picker_unexpected_exception_alerts() -> None:
    picker = PickerMessage()
    callback = FakeCallbackQuery(f"lang:{REQUEST_ID}:ru", picker)
    await on_language_pick(
        callback,
        StubBackendClient(exc=RuntimeError("kaboom")),  # type: ignore[arg-type]
    )
    assert callback.answers == [("Something went wrong", True)]
    assert picker.edits == []


def test_the_answer_counts_the_corrected_tracks_apart() -> None:
    text = msg_retranslate_started(REQUEST_ID, 4, 3, edited=2)
    assert "(1 already" in text
    assert text.endswith("✏️ Corrected by hand, left as they are: 2")


def test_msg_language_picker_text() -> None:
    assert msg_language_picker() == "🌐 Choose translation language:"
