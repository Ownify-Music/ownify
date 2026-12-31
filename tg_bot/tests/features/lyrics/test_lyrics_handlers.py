"""Unit tests for the lyrics feature: `/lyrics` preview, `/retrylyrics`."""

import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from aiogram.filters import CommandObject
from aiogram.types import Message
from tests.contract import check_response
from tests.refusals import (
    CRASHED,
    CRASHED_TEXT,
    DISABLED,
    DISABLED_TEXT,
    NO_REQUEST,
    NO_REQUEST_TEXT,
    NOT_YOURS,
    NOT_YOURS_TEXT,
    RATE_LIMITED,
    RATE_LIMITED_TEXT,
    refused,
)

from app.config import Settings
from app.core.backend_client import BackendClient, BackendError
from app.core.messages import (
    msg_backend_down,
    msg_unexpected_error,
)
from app.features.lyrics.handlers import (
    TrackLyricsArgs,
    cmd_lyrics,
    cmd_retrylyrics,
    on_replace_lyrics,
    parse_track_lyrics_args,
    render_preview,
)
from app.features.lyrics.messages import (
    msg_lyrics_edited,
    msg_lyrics_preview,
    msg_lyrics_usage,
    msg_retrylyrics_started,
    msg_retrylyrics_usage,
)

REQUEST_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"
RETRY_202 = check_response(
    "POST",
    f"/api/v1/requests/{REQUEST_ID}/tracks/3/retry-lyrics",
    {
        "request_id": REQUEST_ID,
        "track_number": 3,
        "status": "processing_lyrics",
    },
)
PREVIEW: dict[str, Any] = check_response(
    "GET",
    f"/api/v1/requests/{REQUEST_ID}/tracks/3/lyrics",
    {
        "track_id": 101,
        "track_number": 3,
        "title": "Airbag",
        "lyrics_status": "translated",
        "lyrics_kind": "synced",
        "source_language": "en",
        "content": "[00:00.00]Ground control to Major Tom.",
        "content_truncated": True,
    },
)


class FakeMessage:
    """Minimal message double recording replies."""

    def __init__(self, user_id: int = 123) -> None:
        self.from_user = SimpleNamespace(id=user_id)
        self.answers: list[str] = []

    async def answer(self, text: str, reply_markup: Any = None) -> None:
        self.answers.append(text)
        self.markup = reply_markup


class PickerMessage(FakeMessage):
    """Message double recording in-place edits of the picker message."""

    def __init__(self) -> None:
        super().__init__()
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
    """Backend double recording every call it receives."""

    def __init__(
        self,
        preview: dict[str, Any] | None = None,
        exc: Exception | None = None,
    ) -> None:
        self.preview = PREVIEW if preview is None else preview
        self.exc = exc
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def _record(self, name: str, payload: dict[str, Any]) -> None:
        self.calls.append((name, payload))
        if self.exc is not None:
            raise self.exc

    async def retry_lyrics(
        self,
        request_id: str,
        track_number: int,
        *,
        telegram_user_id: int,
        replace_edited: bool = False,
    ) -> dict[str, Any]:
        self._record(
            "retry_lyrics",
            {
                "request_id": request_id,
                "track_number": track_number,
                "telegram_user_id": telegram_user_id,
                **({"replace_edited": True} if replace_edited else {}),
            },
        )
        return RETRY_202

    async def get_lyrics_preview(
        self, request_id: str, track_number: int, *, telegram_user_id: int
    ) -> dict[str, Any]:
        self._record(
            "get_lyrics_preview",
            {
                "request_id": request_id,
                "track_number": track_number,
                "telegram_user_id": telegram_user_id,
            },
        )
        return self.preview


def _command(name: str, args: str) -> CommandObject:
    return CommandObject(prefix="/", command=name, args=args)


async def _run_retry(args: str, backend: StubBackendClient) -> FakeMessage:
    message = FakeMessage()
    await cmd_retrylyrics(
        message,
        _command("retrylyrics", args),
        backend,  # type: ignore[arg-type]
    )
    return message


async def _run_preview(args: str, backend: StubBackendClient) -> FakeMessage:
    message = FakeMessage()
    await cmd_lyrics(
        message,
        _command("lyrics", args),
        backend,  # type: ignore[arg-type]
    )
    return message


# ---------------------------------------------------------------- arg parsing


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (f"{REQUEST_ID} 3", TrackLyricsArgs(REQUEST_ID, 3)),
        (f"  {REQUEST_ID}   1  ", TrackLyricsArgs(REQUEST_ID, 1)),
        (f"{REQUEST_ID.upper()} 12", TrackLyricsArgs(REQUEST_ID.upper(), 12)),
        (f"{REQUEST_ID} 9999", TrackLyricsArgs(REQUEST_ID, 9999)),
    ],
)
def test_parse_track_lyrics_args_valid(args: str, expected: TrackLyricsArgs) -> None:
    assert parse_track_lyrics_args(args) == expected


@pytest.mark.parametrize(
    "args",
    [
        "",
        "   ",
        "nothex 3",
        REQUEST_ID,
        f"{REQUEST_ID} 3 extra",
        f"{REQUEST_ID} 0",
        f"{REQUEST_ID} -1",
        f"{REQUEST_ID} abc",
        f"{REQUEST_ID} 3.5",
        f"{REQUEST_ID} 10000",
        f"{REQUEST_ID}9999",
    ],
)
def test_parse_track_lyrics_args_usage(args: str) -> None:
    assert parse_track_lyrics_args(args) is None


# --------------------------------------------------------------- /retrylyrics


@pytest.mark.asyncio
async def test_retrylyrics_happy_path() -> None:
    backend = StubBackendClient()
    message = await _run_retry(f"{REQUEST_ID} 3", backend)
    assert backend.calls == [
        (
            "retry_lyrics",
            {"request_id": REQUEST_ID, "track_number": 3, "telegram_user_id": 123},
        )
    ]
    assert message.answers == [msg_retrylyrics_started(REQUEST_ID, 3)]


@pytest.mark.parametrize("args", ["", REQUEST_ID, f"{REQUEST_ID} x", "nothex 3"])
@pytest.mark.asyncio
async def test_retrylyrics_usage(args: str) -> None:
    backend = StubBackendClient()
    message = await _run_retry(args, backend)
    assert backend.calls == []
    assert message.answers == [msg_retrylyrics_usage()]


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (NO_REQUEST, NO_REQUEST_TEXT),
        (NOT_YOURS, NOT_YOURS_TEXT),
        (DISABLED, DISABLED_TEXT),
        (RATE_LIMITED, RATE_LIMITED_TEXT),
        (CRASHED, CRASHED_TEXT),
        (refused(409, "up_to_date"), "⚠️ The lyrics are already up to date"),
        (BackendError(None, "connection refused"), msg_backend_down()),
    ],
)
@pytest.mark.asyncio
async def test_retrylyrics_error_mapping(exc: BackendError, expected: str) -> None:
    message = await _run_retry(f"{REQUEST_ID} 3", StubBackendClient(exc=exc))
    assert message.answers == [expected]


@pytest.mark.asyncio
async def test_corrected_lyrics_are_replaced_only_after_a_question() -> None:
    message = await _run_retry(
        f"{REQUEST_ID} 3", StubBackendClient(exc=refused(409, "lyrics_edited"))
    )
    assert message.answers == [msg_lyrics_edited()]
    [[button]] = message.markup.inline_keyboard

    backend, question = StubBackendClient(), PickerMessage()
    callback = FakeCallbackQuery(button.callback_data, question)
    await on_replace_lyrics(callback, backend)  # type: ignore[arg-type]
    assert backend.calls[0][1]["replace_edited"] is True
    assert question.edits == [(msg_retrylyrics_started(REQUEST_ID, 3), None)]
    assert callback.answers == [(None, False)]


@pytest.mark.parametrize("data", ["relyr:", "relyr:x:1", f"relyr:{REQUEST_ID}:0"])
@pytest.mark.asyncio
async def test_a_broken_replace_button(data: str) -> None:
    backend, callback = StubBackendClient(), FakeCallbackQuery(data, PickerMessage())
    await on_replace_lyrics(callback, backend)  # type: ignore[arg-type]
    assert backend.calls == []
    assert callback.answers[0][1] is True


@pytest.mark.asyncio
async def test_retrylyrics_unexpected_exception() -> None:
    backend = StubBackendClient(exc=RuntimeError("kaboom"))
    message = await _run_retry(f"{REQUEST_ID} 3", backend)
    assert message.answers == [msg_unexpected_error()]


# ------------------------------------------------------------------ /lyrics


@pytest.mark.asyncio
async def test_lyrics_preview_uses_a_single_round_trip() -> None:
    backend = StubBackendClient()
    message = await _run_preview(f"{REQUEST_ID} 3", backend)
    assert backend.calls == [
        (
            "get_lyrics_preview",
            {"request_id": REQUEST_ID, "track_number": 3, "telegram_user_id": 123},
        )
    ]
    assert message.answers == [render_preview(PREVIEW, 3)]


@pytest.mark.asyncio
async def test_lyrics_preview_renders_status_language_and_truncation() -> None:
    message = await _run_preview(f"{REQUEST_ID} 3", StubBackendClient())
    text = message.answers[0]
    assert "🎤 Airbag (3)" in text
    assert "Status: translated · Language: en" in text
    assert "Ground control to Major Tom." in text
    assert text.endswith("⋯ truncated")


@pytest.mark.asyncio
async def test_lyrics_preview_without_truncation_marker() -> None:
    backend = StubBackendClient(preview={**PREVIEW, "content_truncated": False})
    message = await _run_preview(f"{REQUEST_ID} 3", backend)
    assert "⋯ truncated" not in message.answers[0]


@pytest.mark.asyncio
async def test_lyrics_preview_unknown_language_and_status() -> None:
    backend = StubBackendClient(
        preview={"content": "line", "source_language": None},
    )
    message = await _run_preview(f"{REQUEST_ID} 3", backend)
    text = message.answers[0]
    assert "Status: unknown · Language: unknown" in text
    assert "🎤 Unknown (3)" in text


@pytest.mark.asyncio
async def test_lyrics_preview_escapes_html() -> None:
    backend = StubBackendClient(
        preview={**PREVIEW, "title": "A&B <i>", "content": "1 < 2 & 3"},
    )
    message = await _run_preview(f"{REQUEST_ID} 3", backend)
    text = message.answers[0]
    assert "A&amp;B &lt;i&gt;" in text
    assert "A&B <i>" not in text
    assert "1 &lt; 2 &amp; 3" in text
    assert "1 < 2 & 3" not in text


@pytest.mark.asyncio
async def test_lyrics_preview_without_file_is_404() -> None:
    backend = StubBackendClient(exc=refused(404, "lyrics_not_found"))
    message = await _run_preview(f"{REQUEST_ID} 3", backend)
    assert message.answers == ["⚠️ There are no saved lyrics for this track"]


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (NOT_YOURS, NOT_YOURS_TEXT),
        (RATE_LIMITED, RATE_LIMITED_TEXT),
        (CRASHED, CRASHED_TEXT),
        (BackendError(None, "timeout"), msg_backend_down()),
    ],
)
@pytest.mark.asyncio
async def test_lyrics_preview_error_mapping(exc: BackendError, expected: str) -> None:
    message = await _run_preview(f"{REQUEST_ID} 3", StubBackendClient(exc=exc))
    assert message.answers == [expected]


@pytest.mark.asyncio
async def test_lyrics_usage_never_calls_the_backend() -> None:
    backend = StubBackendClient()
    message = await _run_preview(f"{REQUEST_ID}", backend)
    assert backend.calls == []
    assert message.answers == [msg_lyrics_usage()]


@pytest.mark.asyncio
async def test_lyrics_unexpected_exception() -> None:
    backend = StubBackendClient(exc=RuntimeError("kaboom"))
    message = await _run_preview(f"{REQUEST_ID} 3", backend)
    assert message.answers == [msg_unexpected_error()]


# -------------------------------------------------------------- template unit


def test_msg_lyrics_preview_shape() -> None:
    text = msg_lyrics_preview("Airbag", 3, "translated", "en", "hello", True)
    assert text == (
        "🎤 Airbag (3)\n"
        "Status: translated · Language: en\n"
        "<pre>hello</pre>\n"
        "⋯ truncated"
    )


# ------------------------------------------------------------- router ordering


def test_lyrics_router_precedes_the_fallback(make_dispatcher: Any) -> None:
    dispatcher = make_dispatcher(Settings(_env_file=None))  # type: ignore[call-arg]
    names = [sub_router.name for sub_router in dispatcher.sub_routers]
    assert names.index("lyrics") < names.index("fallback")
    assert names.index("retranslate") < names.index("fallback")
    assert names[-1] == "fallback"


# ------------------------------------------------------------- backend client


def _capturing_client(
    captured: dict[str, Any],
    status_code: int = 200,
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
async def test_get_lyrics_preview_sends_get_by_track_number() -> None:
    captured: dict[str, Any] = {}
    client = _capturing_client(captured, body=PREVIEW)
    try:
        data = await client.get_lyrics_preview(REQUEST_ID, 3, telegram_user_id=123)
    finally:
        await client.aclose()
    assert data == PREVIEW
    assert captured["method"] == "GET"
    assert captured["url"] == (
        f"http://backend:8000/api/v1/requests/{REQUEST_ID}/tracks/3/lyrics"
        "?telegram_user_id=123"
    )
    assert captured["token"] == "secret"


@pytest.mark.asyncio
async def test_retry_lyrics_sends_post_with_only_the_acting_user() -> None:
    captured: dict[str, Any] = {}
    client = _capturing_client(captured, status_code=202, body=RETRY_202)
    try:
        data = await client.retry_lyrics(REQUEST_ID, 3, telegram_user_id=123)
    finally:
        await client.aclose()
    assert data == RETRY_202
    assert captured["method"] == "POST"
    assert captured["url"] == (
        f"http://backend:8000/api/v1/requests/{REQUEST_ID}/tracks/3/retry-lyrics"
    )
    assert captured["json"] == {"telegram_user_id": 123}


@pytest.mark.asyncio
async def test_get_lyrics_preview_raises_backend_error_on_404() -> None:
    captured: dict[str, Any] = {}
    client = _capturing_client(
        captured, status_code=404, body={"detail": "No lyrics file for this track"}
    )
    try:
        with pytest.raises(BackendError) as exc_info:
            await client.get_lyrics_preview(REQUEST_ID, 3, telegram_user_id=123)
    finally:
        await client.aclose()
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "No lyrics file for this track"


@pytest.mark.asyncio
async def test_retry_lyrics_raises_backend_error_on_409() -> None:
    captured: dict[str, Any] = {}
    client = _capturing_client(
        captured, status_code=409, body={"detail": "Track lyrics are up to date"}
    )
    try:
        with pytest.raises(BackendError) as exc_info:
            await client.retry_lyrics(REQUEST_ID, 3, telegram_user_id=123)
    finally:
        await client.aclose()
    assert exc_info.value.status_code == 409
