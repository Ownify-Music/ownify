"""Tests for deleting the files of a request from its `/status` card."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import Message
from tests.contract import check_response
from tests.refusals import refused

from app.core.callbacks import decode_deletion, encode_deletion
from app.features.tracking.card import status_card
from app.features.tracking.deletion import on_deletion

RID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"
PREVIEW: dict[str, Any] = {
    "items": [
        {
            "kind": "album",
            "id": None,
            "title": "Bob & Co",
            "artist": "Alice",
            "tracks": 3,
        }
    ],
    "tracks": 3,
    "free_bytes": 1_288_490_188,
    "shared_bytes": 0,
    "unknown_tracks": 0,
    "requested_by_others": False,
}
DETAIL = {
    "request_id": RID,
    "status": "completed",
    "artist_name": "Alice",
    "album_name": "Bob & Co",
    "tracks": [{"title": "One", "lyrics_status": "translated"}],
}


class Backend:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls: list[str] = []

    def _answer(self, name: str, method: str, path: str, body: Any) -> Any:
        self.calls.append(name)
        if self.error:
            raise self.error
        return check_response(method, f"/api/v1/requests/{RID}{path}", body)

    async def preview_deletion(self, request_id: str, user_id: int) -> Any:
        assert (request_id, user_id) == (RID, 7)
        return self._answer("preview", "GET", "/deletion", PREVIEW)

    async def delete_files(self, request_id: str, user_id: int) -> Any:
        assert (request_id, user_id) == (RID, 7)
        result = {**PREVIEW, "failed": ["Two <b>"]}
        return self._answer("delete", "DELETE", "/files", result)

    async def get_request(self, request_id: str, *, telegram_user_id: int) -> Any:
        assert (request_id, telegram_user_id) == (RID, 7)
        return self._answer("detail", "GET", "", DETAIL)


async def _tap(step: str, backend: Backend, age: timedelta = timedelta()) -> Any:
    message = MagicMock(spec=Message)
    message.edit_text = AsyncMock()
    message.date = datetime.now(UTC) - timedelta(days=9)
    message.edit_date = int((datetime.now(UTC) - age).timestamp())
    callback = SimpleNamespace(
        data=encode_deletion(step, RID),
        message=message,
        from_user=SimpleNamespace(id=7),
        answer=AsyncMock(),
    )
    await on_deletion(callback, backend)  # type: ignore[arg-type]
    return callback


def _buttons(markup: Any) -> list[tuple[str, str]]:
    return [
        (button.text, button.callback_data)
        for row in markup.inline_keyboard
        for button in row
    ]


def test_codec() -> None:
    for step in ("ask", "delete", "keep"):
        data = encode_deletion(step, RID)
        assert len(data.encode()) <= 64
        assert decode_deletion(data) == (step, RID)
    for bad in ("del:x:" + RID, "del:a:short", "hist:p2", "del:"):
        assert decode_deletion(bad) is None


@pytest.mark.parametrize(
    ("change", "offered"),
    [
        ({}, True),
        ({"status": "completed_partial"}, True),
        ({"status": "processing_lyrics"}, False),
        ({"tracks": [], "deleted_at": "2026-12-01T10:00:00Z"}, False),
    ],
)
def test_the_card_offers_it_for_finished_requests_with_files(
    change: dict[str, Any], offered: bool
) -> None:
    _, markup = status_card({**DETAIL, **change})
    assert (markup is not None) is offered
    if markup:
        assert _buttons(markup) == [("🗑 Delete from the library", f"del:a:{RID}")]


@pytest.mark.asyncio
async def test_a_tap_asks_first() -> None:
    backend = Backend()
    callback = await _tap("ask", backend, age=timedelta(days=3))

    assert backend.calls == ["preview"]
    text = callback.message.edit_text.await_args.args[0]
    assert "Alice — Bob &amp; Co" in text
    assert "Tracks: 3" in text
    assert "Frees 1.2 GB" in text
    assert "cannot be undone" in text
    markup = callback.message.edit_text.await_args.kwargs["reply_markup"]
    assert _buttons(markup) == [
        ("Delete", f"del:y:{RID}"),
        ("Cancel", f"del:n:{RID}"),
    ]


@pytest.mark.asyncio
async def test_yes_deletes_and_names_what_stayed() -> None:
    backend = Backend()
    callback = await _tap("delete", backend)

    assert backend.calls == ["delete"]
    text = callback.message.edit_text.await_args.args[0]
    assert "Deleted tracks: 2" in text
    assert "Could not be removed: Two &lt;b&gt;" in text


@pytest.mark.asyncio
async def test_an_old_question_is_asked_again() -> None:
    backend = Backend()
    callback = await _tap("delete", backend, age=timedelta(hours=2))

    assert backend.calls == ["preview"]
    assert callback.answer.await_args.kwargs["show_alert"] is True


@pytest.mark.asyncio
async def test_no_brings_the_card_back() -> None:
    backend = Backend()
    callback = await _tap("keep", backend)

    assert backend.calls == ["detail"]
    assert "Bob &amp; Co" in callback.message.edit_text.await_args.args[0]


@pytest.mark.asyncio
async def test_a_refusal_is_an_alert_and_leaves_the_card() -> None:
    callback = await _tap("delete", Backend(refused(409, "album_busy")))

    callback.message.edit_text.assert_not_awaited()
    assert "still working on these files" in callback.answer.await_args.args[0]
