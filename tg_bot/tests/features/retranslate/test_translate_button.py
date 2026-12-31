"""The `[ 🌐 Translate (N tracks) ]` button of final cards."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import InlineKeyboardMarkup, Message
from tests.contract import check_notification

from app.core.callbacks import decode_translate, encode_translate
from app.features.retranslate.handlers import on_translate_button
from app.features.retranslate.messages import msg_language_picker
from app.internal_api import messages
from app.internal_api.card_buttons import reply_markup_for
from app.internal_api.envelope import NotifyEnvelope

KINDS = messages.core_kinds()

REQUEST_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"


def _envelope(kind: str, **payload: Any) -> NotifyEnvelope:
    check_notification(kind, payload)
    return NotifyEnvelope(
        type=kind, request_id=REQUEST_ID, telegram_user_id=42, payload=payload
    )


def _buttons(markup: InlineKeyboardMarkup | None) -> list[tuple[str, str]]:
    assert markup is not None
    return [
        (b.text, str(b.callback_data)) for row in markup.inline_keyboard for b in row
    ]


def test_translate_codec_round_trip() -> None:
    data = encode_translate(REQUEST_ID)
    assert data == f"tr:{REQUEST_ID}"
    assert len(data.encode()) <= 64
    assert decode_translate(data) == REQUEST_ID
    assert decode_translate("tr:nope") is None
    assert decode_translate(f"cancel:{REQUEST_ID}") is None


def _markup(envelope: NotifyEnvelope) -> InlineKeyboardMarkup | None:
    return reply_markup_for(envelope, KINDS[envelope.type])


def test_final_cards_offer_translation_of_untranslated_tracks() -> None:
    markup = _markup(
        _envelope("lyrics_completed", untranslated_tracks=3, translation_available=True)
    )

    assert _buttons(markup) == [("🌐 Translate (3 tracks)", f"tr:{REQUEST_ID}")]


@pytest.mark.parametrize(
    "payload",
    [
        {"untranslated_tracks": 0, "translation_available": True},
        {"untranslated_tracks": 3, "translation_available": False},
        {},
    ],
)
def test_no_translate_button_without_work_or_translation(payload: dict) -> None:
    assert _markup(_envelope("lyrics_completed", **payload)) is None


def test_summaries_name_the_untranslated_tracks() -> None:
    lyrics = messages.render_lyrics_completed(
        {
            "artist_name": "Radiohead",
            "album_name": "OK Computer",
            "translated_tracks": 1,
            "total_tracks": 12,
            "untranslated_tracks": 11,
        }
    )

    assert lyrics.endswith("\n🌐 11 untranslated — original lyrics saved")
    assert "untranslated" not in messages.render_lyrics_completed(
        {
            "artist_name": "A",
            "album_name": "B",
            "translated_tracks": 1,
            "total_tracks": 1,
        }
    )


@pytest.mark.asyncio
async def test_the_button_opens_the_language_picker_under_the_card() -> None:
    message = MagicMock(spec=Message)
    message.answer = AsyncMock()
    callback = SimpleNamespace(
        data=encode_translate(REQUEST_ID),
        message=message,
        from_user=SimpleNamespace(id=7),
        answer=AsyncMock(),
    )
    backend = SimpleNamespace(
        get_settings=AsyncMock(return_value={"values": {"target_language": "de"}})
    )

    await on_translate_button(callback, backend)  # type: ignore[arg-type]

    callback.answer.assert_awaited_once_with()
    text = message.answer.await_args.args[0]
    markup = message.answer.await_args.kwargs["reply_markup"]
    assert text == msg_language_picker()
    assert f"lang:{REQUEST_ID}:de" in [data for _, data in _buttons(markup)]


@pytest.mark.asyncio
async def test_an_invalid_button_is_refused() -> None:
    callback = SimpleNamespace(data="tr:bad", message=None, answer=AsyncMock())

    await on_translate_button(callback, SimpleNamespace())  # type: ignore[arg-type]

    callback.answer.assert_awaited_once_with("Invalid selection", show_alert=True)
