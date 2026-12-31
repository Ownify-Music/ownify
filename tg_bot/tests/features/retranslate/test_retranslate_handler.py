"""Unit tests for `/retranslate`, the language picker handoff, and the client."""

import json
import logging
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from aiogram.filters import CommandObject
from aiogram.types import InlineKeyboardMarkup
from tests.refusals import (
    CRASHED,
    CRASHED_TEXT,
    DISABLED,
    DISABLED_TEXT,
    NO_REQUEST,
    NO_REQUEST_TEXT,
    NOT_YOURS,
    NOT_YOURS_TEXT,
    RUNNING,
    RUNNING_TEXT,
    WRONG_STATE,
    WRONG_STATE_TEXT,
    refused,
)

from app.core.backend_client import BackendClient, BackendError
from app.core.messages import (
    msg_backend_down,
    msg_unexpected_error,
)
from app.features.retranslate.handlers import (
    RetranslateArgs,
    cmd_retranslate,
    parse_retranslate_args,
    run_retranslate,
)
from app.features.retranslate.messages import (
    msg_language_picker,
    msg_retranslate_started,
    msg_retranslate_usage,
)

REQUEST_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"
BACKEND_202 = {"reprocessed_tracks": 4, "skipped_tracks": 8}


class FakeMessage:
    """Minimal message double recording replies and their keyboards."""

    def __init__(self, user_id: int = 123) -> None:
        self.from_user = SimpleNamespace(id=user_id)
        self.answers: list[tuple[str, InlineKeyboardMarkup | None]] = []

    async def answer(
        self, text: str, reply_markup: InlineKeyboardMarkup | None = None
    ) -> None:
        self.answers.append((text, reply_markup))


class StubBackendClient:
    """Backend client double returning a canned response or raising."""

    def __init__(
        self,
        response: dict[str, Any] | None = None,
        exc: Exception | None = None,
    ) -> None:
        self.response = BACKEND_202 if response is None else response
        self.exc = exc
        self.calls: list[dict[str, Any]] = []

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
        self.calls.append(
            {
                "request_id": request_id,
                "telegram_user_id": telegram_user_id,
                "force": force,
                "target_language": target_language,
            }
        )
        if self.exc is not None:
            raise self.exc
        return self.response


def _command(args: str) -> CommandObject:
    return CommandObject(prefix="/", command="retranslate", args=args)


async def _run(args: str, backend: StubBackendClient) -> FakeMessage:
    message = FakeMessage()
    await cmd_retranslate(message, _command(args), backend)  # type: ignore[arg-type]
    return message


def _picker_callbacks(keyboard: InlineKeyboardMarkup) -> list[str]:
    return [button.callback_data for row in keyboard.inline_keyboard for button in row]


# ---------------------------------------------------------------- arg parsing


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (REQUEST_ID, RetranslateArgs(REQUEST_ID, False, None)),
        (f"{REQUEST_ID} force", RetranslateArgs(REQUEST_ID, True, None)),
        (f"{REQUEST_ID} FORCE", RetranslateArgs(REQUEST_ID, True, None)),
        (f"{REQUEST_ID} lang:en", RetranslateArgs(REQUEST_ID, False, "en")),
        (f"{REQUEST_ID} force lang:en", RetranslateArgs(REQUEST_ID, True, "en")),
        (f"{REQUEST_ID} lang:en force", RetranslateArgs(REQUEST_ID, True, "en")),
        (f"{REQUEST_ID} lang:RU", RetranslateArgs(REQUEST_ID, False, "RU")),
        (REQUEST_ID.upper(), RetranslateArgs(REQUEST_ID.upper(), False, None)),
        (f"  {REQUEST_ID}   force  lang:de ", RetranslateArgs(REQUEST_ID, True, "de")),
    ],
)
def test_parse_retranslate_args_valid(args: str, expected: RetranslateArgs) -> None:
    assert parse_retranslate_args(args) == expected


@pytest.mark.parametrize(
    "args",
    [
        "",
        "   ",
        "force",
        "lang:en",
        "force lang:en",
        "abc123",
        "9b2f6c1e4a7d4f0e8c3b5a6d7e8f901",
        "9b2f6c1e4a7d4f0e8c3b5a6d7e8f90123",
        "z" * 32,
        "lang:toolong",
    ],
)
def test_parse_retranslate_args_usage(args: str) -> None:
    assert parse_retranslate_args(args) is None


def test_parse_ignores_unknown_tokens(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG, logger="app.features.retranslate.handlers"):
        parsed = parse_retranslate_args(f"{REQUEST_ID} junk force")
    assert parsed == RetranslateArgs(REQUEST_ID, True, None)
    assert any("junk" in record.message for record in caplog.records)


# ------------------------------------------------------------ language picker


@pytest.mark.asyncio
async def test_no_lang_argument_shows_the_picker_and_starts_nothing() -> None:
    backend = StubBackendClient()
    message = await _run(REQUEST_ID, backend)
    assert backend.calls == []
    text, keyboard = message.answers[0]
    assert text == msg_language_picker()
    assert keyboard is not None
    assert len(message.answers) == 1


@pytest.mark.asyncio
async def test_picker_offers_the_languages_and_the_force_toggle() -> None:
    message = await _run(REQUEST_ID, StubBackendClient())
    keyboard = message.answers[0][1]
    assert keyboard is not None
    codes = _picker_callbacks(keyboard)
    assert f"lang:{REQUEST_ID}:de" in codes
    assert f"lang:{REQUEST_ID}:p2" in codes
    assert f"langf:{REQUEST_ID}" in codes


@pytest.mark.asyncio
async def test_force_flag_without_lang_calls_backend_directly() -> None:
    backend = StubBackendClient()
    message = await _run(f"{REQUEST_ID} force", backend)
    assert backend.calls == [
        {
            "request_id": REQUEST_ID,
            "telegram_user_id": 123,
            "force": True,
            "target_language": None,
        }
    ]
    assert "Re-translation started" in message.answers[0][0]
    assert message.answers[0][1] is None


# ------------------------------------------------------------------ handler


@pytest.mark.asyncio
async def test_explicit_lang_bypasses_the_picker() -> None:
    backend = StubBackendClient()
    message = await _run(f"{REQUEST_ID} lang:en", backend)
    assert backend.calls == [
        {
            "request_id": REQUEST_ID,
            "telegram_user_id": 123,
            "force": False,
            "target_language": "en",
        }
    ]
    assert message.answers == [
        (msg_retranslate_started(REQUEST_ID, 4, 8), None),
    ]


@pytest.mark.asyncio
async def test_explicit_lang_with_force_is_combinable() -> None:
    backend = StubBackendClient()
    message = await _run(f"{REQUEST_ID} force lang:de", backend)
    assert backend.calls[0]["force"] is True
    assert backend.calls[0]["target_language"] == "de"
    assert message.answers[0][0] == msg_retranslate_started(REQUEST_ID, 4, 8)


@pytest.mark.parametrize("args", ["", "force", "nothex", f"{REQUEST_ID}g"])
@pytest.mark.asyncio
async def test_handler_usage(args: str) -> None:
    backend = StubBackendClient()
    message = await _run(args, backend)
    assert backend.calls == []
    assert message.answers == [(msg_retranslate_usage(), None)]


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (NO_REQUEST, NO_REQUEST_TEXT),
        (RUNNING, RUNNING_TEXT),
        (WRONG_STATE, WRONG_STATE_TEXT),
        (DISABLED, DISABLED_TEXT),
        (NOT_YOURS, NOT_YOURS_TEXT),
        (CRASHED, CRASHED_TEXT),
        (refused(409, "no_tracks"), "⚠️ This request has no tracks in the library"),
        (BackendError(None, "connection refused"), msg_backend_down()),
    ],
)
@pytest.mark.asyncio
async def test_handler_backend_errors(exc: BackendError, expected: str) -> None:
    message = await _run(f"{REQUEST_ID} lang:ru", StubBackendClient(exc=exc))
    assert message.answers == [(expected, None)]


@pytest.mark.asyncio
async def test_handler_unexpected_exception() -> None:
    message = await _run(
        f"{REQUEST_ID} lang:ru", StubBackendClient(exc=RuntimeError("kaboom"))
    )
    assert message.answers == [(msg_unexpected_error(), None)]


# ------------------------------------------------------- shared run helper


@pytest.mark.asyncio
async def test_run_retranslate_returns_started_text() -> None:
    backend = StubBackendClient()
    text = await run_retranslate(
        backend, REQUEST_ID, telegram_user_id=123, force=True, target_language="ru"
    )
    assert text == msg_retranslate_started(REQUEST_ID, 4, 8)
    assert backend.calls[0]["force"] is True


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (NO_REQUEST, NO_REQUEST_TEXT),
        (RUNNING, RUNNING_TEXT),
        (BackendError(None, "timeout"), msg_backend_down()),
    ],
)
@pytest.mark.asyncio
async def test_run_retranslate_maps_errors(exc: BackendError, expected: str) -> None:
    text = await run_retranslate(
        StubBackendClient(exc=exc), REQUEST_ID, telegram_user_id=123
    )
    assert text == expected


@pytest.mark.asyncio
async def test_run_retranslate_tolerates_missing_counts() -> None:
    backend = StubBackendClient(response={})
    text = await run_retranslate(backend, REQUEST_ID, telegram_user_id=123)
    assert text == msg_retranslate_started(REQUEST_ID, 0, 0)


# ------------------------------------------------------------- backend client


def _capturing_client(
    captured: dict[str, Any],
    status_code: int = 202,
    body: dict[str, Any] | None = None,
) -> BackendClient:
    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["token"] = request.headers.get("X-Internal-Token")
        captured["json"] = json.loads(request.content.decode() or "null")
        return httpx.Response(status_code, json=body or {})

    client = BackendClient("http://backend:8000", "secret")
    client._client = httpx.AsyncClient(
        base_url="http://backend:8000",
        headers={"X-Internal-Token": "secret"},
        transport=httpx.MockTransport(handler),
    )
    return client


@pytest.mark.asyncio
async def test_retranslate_request_sends_post_with_body() -> None:
    captured: dict[str, Any] = {}
    client = _capturing_client(captured, body=BACKEND_202)
    try:
        data = await client.retranslate_request(
            REQUEST_ID, telegram_user_id=123, force=True, target_language="en"
        )
    finally:
        await client.aclose()
    assert data == BACKEND_202
    assert captured["method"] == "POST"
    assert (
        captured["url"]
        == f"http://backend:8000/api/v1/requests/{REQUEST_ID}/retranslate"
    )
    assert captured["token"] == "secret"
    assert captured["json"] == {
        "telegram_user_id": 123,
        "force": True,
        "target_language": "en",
    }


@pytest.mark.asyncio
async def test_retranslate_request_omits_none_fields() -> None:
    captured: dict[str, Any] = {}
    client = _capturing_client(captured, body=BACKEND_202)
    try:
        await client.retranslate_request(REQUEST_ID, telegram_user_id=123)
    finally:
        await client.aclose()
    assert captured["json"] == {"telegram_user_id": 123, "force": False}


@pytest.mark.asyncio
async def test_retranslate_request_raises_backend_error_on_404() -> None:
    captured: dict[str, Any] = {}
    client = _capturing_client(
        captured, status_code=404, body={"detail": "Request not found"}
    )
    try:
        with pytest.raises(BackendError) as exc_info:
            await client.retranslate_request(REQUEST_ID, telegram_user_id=123)
    finally:
        await client.aclose()
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Request not found"
