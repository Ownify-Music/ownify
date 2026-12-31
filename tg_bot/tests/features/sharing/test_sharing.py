"""Shared links: the button, the card behind a link, and asking for it again."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

from aiogram.types import CallbackQuery, Message
from tests.contract import check_response
from tests.refusals import NOT_EDITABLE, refused

from app.core.access import AccessList
from app.core.sharing import share_button
from app.features.sharing.handlers import on_request_shared, on_shared
from app.internal_api.card_buttons import final_markup
from app.internal_api.envelope import NotifyEnvelope
from app.internal_api.messages import core_kinds

RID = "a" * 32
PAYLOAD = f"req_{RID}"
BOT: Any = MagicMock(me=AsyncMock(return_value=SimpleNamespace(username="ownify_bot")))
SETTINGS: Any = SimpleNamespace(mini_app_url="https://music.example/")


async def test_there_must_be_somebody_to_share_with() -> None:
    assert await share_button(BOT, AccessList([1]), PAYLOAD, "Kino") is None
    assert await share_button(BOT, None, PAYLOAD, "Kino") is None
    button = await share_button(BOT, AccessList([1, 2]), PAYLOAD, "Kino — Noch")
    assert button is not None and button.url is not None
    assert button.url.startswith("https://t.me/share/url?url=https%3A%2F%2Ft.me%2Fown")
    assert f"start%3D{PAYLOAD}" in button.url


async def test_a_final_card_can_be_shared() -> None:
    envelope = NotifyEnvelope(
        type="lyrics_completed",
        request_id=RID,
        telegram_user_id=1,
        payload={"artist_name": "Kino", "album_name": "Noch"},
    )
    kinds = core_kinds()

    async def rows(kind: str) -> int:
        markup = await final_markup(
            BOT, AsyncMock(), envelope, kinds[kind], None, AccessList([1, 2])
        )
        return len(markup.inline_keyboard) if markup else 0

    assert await rows("lyrics_completed") == 1
    assert await rows("lyrics_started") == 0


def _shared(**fields: Any) -> dict[str, Any]:
    shared = {
        "artist_name": "Kino",
        "album_name": "Noch <3",
        "track_title": None,
        "quality": "FLAC 16/44.1",
        "album_id": "al-1",
        "can_request": False,
        **fields,
    }
    return check_response("GET", "/api/v1/shared/{payload}", shared)


async def _open(backend: Any) -> tuple[str, Any]:
    message: Any = SimpleNamespace(answer=AsyncMock())
    command: Any = SimpleNamespace(args=PAYLOAD)
    await on_shared(message, command, backend, SETTINGS)
    call = message.answer.await_args
    return call.args[0], call.kwargs.get("reply_markup")


async def test_the_card_opens_the_album() -> None:
    backend = MagicMock(get_shared=AsyncMock(return_value=_shared()))
    text, markup = await _open(backend)
    assert text == "🎵 <b>Kino — Noch &lt;3</b>\n🎧 FLAC 16/44.1"
    [[button]] = markup.inline_keyboard
    assert button.web_app.url == "https://music.example/library/album/al-1"


async def test_the_card_of_a_song_that_is_gone() -> None:
    shared = _shared(track_title="Mama", quality=None, album_id=None, can_request=True)
    text, markup = await _open(MagicMock(get_shared=AsyncMock(return_value=shared)))
    assert text.startswith("🎵 <b>Kino — Mama</b>\n💿 Noch &lt;3\n\n")
    [[button]] = markup.inline_keyboard
    assert button.callback_data == f"shared:{PAYLOAD}"
    assert len(button.callback_data) <= 64


async def test_a_link_to_nothing() -> None:
    error = refused(404, "nothing_shared")
    text, _ = await _open(MagicMock(get_shared=AsyncMock(side_effect=error)))
    assert "leads nowhere" in text


def _tap() -> Any:
    message = MagicMock(spec=Message, edit_text=AsyncMock(), message_id=2)
    message.chat, message.html_text = SimpleNamespace(id=1), "before"
    message.reply_markup = "buttons"
    return MagicMock(
        spec=CallbackQuery,
        data=f"shared:{PAYLOAD}",
        message=message,
        from_user=SimpleNamespace(id=9),
        answer=AsyncMock(),
    )


async def test_the_message_becomes_the_card_of_the_request() -> None:
    callback, backend = _tap(), MagicMock(request_shared=AsyncMock())
    await on_request_shared(callback, backend)
    backend.request_shared.assert_awaited_once_with(
        PAYLOAD, telegram_user_id=9, telegram_chat_id=1, telegram_message_id=2
    )
    callback.message.edit_text.assert_awaited_once()


async def test_a_message_that_cannot_be_edited_is_no_obstacle() -> None:
    callback, backend = _tap(), MagicMock(request_shared=AsyncMock())
    callback.message.edit_text.side_effect = NOT_EDITABLE
    await on_request_shared(callback, backend)
    backend.request_shared.assert_awaited_once()
    callback.answer.assert_awaited_once_with()

    backend.request_shared.side_effect = refused(409, "not_retryable")
    await on_request_shared(callback, backend)
    assert callback.answer.await_args.kwargs["show_alert"] is True


async def test_a_refusal_brings_the_message_back() -> None:
    callback = _tap()
    error = refused(409, "not_retryable")
    await on_request_shared(
        callback, MagicMock(request_shared=AsyncMock(side_effect=error))
    )
    callback.message.edit_text.assert_awaited_with(
        text="before", reply_markup="buttons"
    )
    assert callback.answer.await_args.kwargs["show_alert"] is True
