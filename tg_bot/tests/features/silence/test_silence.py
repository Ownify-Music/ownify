"""Long silence: the question, the two buttons, the answers."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import Message
from tests.contract import check_response
from tests.refusals import refused

from app.core.callbacks import decode_silence, encode_silence
from app.features.silence.handlers import on_silence
from app.features.silence.messages import render_silence_found, silence_keyboard

RID = "a" * 32
PAYLOAD = {
    "artist_name": "Band & Co",
    "album_name": "One",
    "count": 12,
    "tracks": [
        {"title": "First <b>", "leading_ms": 0, "trailing_ms": 72_300},
        {"title": "Last", "leading_ms": 6000, "trailing_ms": 400},
    ],
}


class Backend:
    def __init__(self, error: Exception | None = None) -> None:
        self.error, self.calls = error, []

    async def trim_silence(self, request_id: str, user: int) -> Any:
        self.calls.append(("trim", request_id, user))
        if self.error:
            raise self.error
        body = {"tracks": 1, "removed_ms": 71_000, "failed": ["Last <i>"]}
        check_response("POST", "/api/v1/requests/{request_id}/silence", body)
        return body

    async def leave_silence(self, request_id: str, user: int) -> None:
        self.calls.append(("leave", request_id, user))


async def _tap(step: str, backend: Backend) -> Any:
    message = MagicMock(spec=Message)
    message.html_text = render_silence_found(PAYLOAD)
    message.edit_text = AsyncMock()
    callback = SimpleNamespace(
        data=encode_silence(step, RID),
        message=message,
        from_user=SimpleNamespace(id=7),
        answer=AsyncMock(),
    )
    await on_silence(callback, backend)  # type: ignore[arg-type]
    return callback


def test_the_question() -> None:
    assert render_silence_found(PAYLOAD) == (
        "✂️ <b>Long silence</b>\nBand &amp; Co — One\n\n"
        "<b>First &lt;b&gt;</b>\nSilence at the end: 1:12\n\n"
        "<b>Last</b>\nSilence at the beginning: 0:06\n\n"
        "…and 10 more\n\n"
        "Trim it? The music does not change, but what is cut off is gone for good."
    )
    [row] = silence_keyboard(RID).inline_keyboard
    assert [(b.text, b.callback_data) for b in row] == [
        ("Trim", f"sil:t:{RID}"),
        ("Leave", f"sil:l:{RID}"),
    ]


def test_codec() -> None:
    for bad in ("sil:x:" + RID, "sil:t:short", "del:a:" + RID):
        assert decode_silence(bad) is None


@pytest.mark.asyncio
async def test_trim() -> None:
    backend = Backend()
    callback = await _tap("trim", backend)
    assert backend.calls == [("trim", RID, 7)]
    callback.answer.assert_awaited_once_with("Trimming…")
    text = callback.message.edit_text.await_args.args[0]
    assert "First &lt;b&gt;" in text
    assert "gone for good" not in text
    assert text.endswith(
        "✅ Trimmed: 1:11 of silence less\n⚠️ Could not be trimmed: Last &lt;i&gt;"
    )
    assert callback.message.edit_text.await_args.kwargs["reply_markup"] is None


@pytest.mark.asyncio
async def test_leave() -> None:
    backend = Backend()
    callback = await _tap("leave", backend)
    assert backend.calls == [("leave", RID, 7)]
    assert "will not be offered again" in callback.message.edit_text.await_args.args[0]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "again"),
    [
        (refused(409, "album_busy"), True),
        (refused(409, "track_changed"), False),
        (RuntimeError("x"), True),
    ],
)
async def test_a_refusal(error: Exception, again: bool) -> None:
    callback = await _tap("trim", Backend(error))
    markup = callback.message.edit_text.await_args.kwargs["reply_markup"]
    assert (markup is not None) is again
    assert "gone for good" not in callback.message.edit_text.await_args.args[0]
