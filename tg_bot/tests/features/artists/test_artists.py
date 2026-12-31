"""The artist card: its text, its buttons, and how it fills while it is read."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.filters import CommandObject
from aiogram.types import InlineKeyboardButton, Message
from tests.contract import check_notification
from tests.refusals import refused

from app.core.callbacks import decode_artist, encode_artist
from app.core.texts import use_locale
from app.extensions import BotRegistry
from app.features.artists import handlers
from app.features.artists.keyboards import build_artist_keyboard
from app.features.artists.messages import first_sentences, msg_artist
from app.internal_api.card_buttons import reply_markup_for
from app.internal_api.envelope import NotifyEnvelope
from app.internal_api.messages import core_kinds

RID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"
MBID = "064db6e8-fdfb-4acb-a327-fc2de75b37de"
KINO: dict[str, Any] = {
    "state": "ready",
    "name": "Кино",
    "mbid": MBID,
    "library_id": "a/1",
    "albums_in_library": 7,
    "genres": ["post-punk", "new wave"],
    "biography": {
        "text": "Kino was a band & more.",
        "language": "en",
        "url": "https://en.wikipedia.org/wiki/Kino?a=1&b=2",
        "license": "CC BY-SA 4.0",
    },
    "similar": [
        {"name": "Сплин", "mbid": MBID, "library_id": "a2"},
        *({"name": "x" * 50, "mbid": MBID, "library_id": None} for _ in range(8)),
    ],
}
NOTHING = {"name": "Nobody", "genres": [], "biography": None, "similar": []}


def test_the_codec() -> None:
    assert decode_artist(encode_artist(request_id=RID) or "") == {"request_id": RID}
    assert decode_artist(encode_artist(mbid=MBID) or "") == {"mbid": MBID}
    assert decode_artist(encode_artist(name="Кино: 1") or "") == {"name": "Кино: 1"}
    assert encode_artist(name="Кино" * 9) is None
    for data in ("art:r:x", f"art:m:{RID}", "art:", "art:n:", f"tr:{RID}"):
        assert decode_artist(data) is None


def test_the_card() -> None:
    assert msg_artist(KINO) == (
        "🎤 <b>Кино</b>\n<i>post-punk · new wave</i>\n7 albums in library\n\n"
        "Kino was a band &amp; more.\n"
        '<a href="https://en.wikipedia.org/wiki/Kino?a=1&amp;b=2">Wikipedia</a>'
        " · CC BY-SA 4.0\n\n<b>Similar artists</b>"
    )
    with use_locale("ru"):
        assert "Wikipedia</a> (английский) · CC" in msg_artist(KINO)
    assert msg_artist(NOTHING) == (
        "🎤 <b>Nobody</b>\n\nNothing is known about this artist yet."
    )


def test_a_long_biography_ends_with_a_sentence() -> None:
    sentence = "Группа выпустила альбом. "
    text = first_sentences(sentence * 60)
    assert len(text) <= 700 and text.endswith("альбом.")
    assert first_sentences("Short.") == "Short."
    endless = first_sentences("слово " * 300)
    assert len(endless) <= 700 and endless.endswith("слово…")
    assert first_sentences("歌" * 900) == "歌" * 699 + "…"
    assert first_sentences("Кино… " + "歌" * 900) == "Кино… " + "歌" * 693 + "…"


def test_the_buttons() -> None:
    rows = [[InlineKeyboardButton(text="Follow", callback_data="x")]]
    markup = build_artist_keyboard(KINO, "https://music.example/", rows)
    assert markup is not None
    library, module, *similar = markup.inline_keyboard
    assert library[0].web_app is not None
    assert library[0].web_app.url == "https://music.example/library/artist/a%2F1"
    assert module[0].text == "Follow"
    assert [len(row) for row in similar] == [2, 2, 2]
    assert similar[0][0].text == "💿 Сплин"
    assert len(similar[0][1].text) == 30
    # without the address of the Mini App there is nothing to open
    markup = build_artist_keyboard({**KINO, "similar": []})
    assert markup is None


@pytest.mark.parametrize(
    ("known", "untranslated", "rows"),
    [(True, 3, 2), (True, 0, 1), (False, 3, 1), (None, 0, 0)],
)
def test_the_summary_offers_the_artist(
    known: bool | None, untranslated: int, rows: int
) -> None:
    payload: dict[str, Any] = {
        "artist_name": "Кино",
        "untranslated_tracks": untranslated,
        **({} if known is None else {"artist_known": known}),
    }
    check_notification("lyrics_completed", payload)
    envelope = NotifyEnvelope(
        type="lyrics_completed", request_id=RID, telegram_user_id=1, payload=payload
    )
    markup = reply_markup_for(envelope, core_kinds()["lyrics_completed"])
    assert (len(markup.inline_keyboard) if markup else 0) == rows
    if markup and known:
        assert markup.inline_keyboard[-1][0].callback_data == f"art:r:{RID}"


class _Backend:
    def __init__(self, *answers: Any) -> None:
        self.answers = list(answers)
        self.asked: list[Any] = []

    async def get_artist(self, user_id: int, **asked: str) -> dict[str, Any]:
        self.asked.append((user_id, asked))
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer


def _chat() -> tuple[Any, list[str]]:
    """A message whose answer is the card, and what the card said."""
    said: list[str] = []
    card = MagicMock(spec=Message)

    async def edit(text: str, **options: Any) -> None:
        assert options["link_preview_options"].is_disabled
        said.append(text)

    async def answer(text: str, **options: Any) -> Any:
        said.append(text)
        return card

    card.edit_text = edit
    message = MagicMock(spec=Message)
    message.answer = answer
    message.from_user = SimpleNamespace(id=7)
    return message, said


async def _ask(message: Any, backend: _Backend, args: str | None = "Кино") -> None:
    await handlers.on_artist(
        message,
        CommandObject(command="artist", args=args),
        backend,  # type: ignore[arg-type]
        SimpleNamespace(mini_app_url=""),  # type: ignore[arg-type]
        BotRegistry(),
    )


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handlers, "POLL_SECONDS", 0)


async def test_the_command_needs_a_name() -> None:
    message, said = _chat()
    backend = _Backend(KINO)
    await _ask(message, backend, " ")
    assert "/artist name" in said[0] and backend.asked == []


async def test_the_card_fills_while_it_is_read() -> None:
    message, said = _chat()
    pending = {**NOTHING, "name": "Кино", "state": "pending"}
    partial = {**KINO, "state": "pending", "similar": []}
    backend = _Backend(pending, pending, partial, KINO)
    await _ask(message, backend)
    assert backend.asked[0] == (7, {"name": "Кино"})
    assert said == [
        "🎤 Looking up the artist…",
        msg_artist(partial),
        msg_artist(KINO),
    ]


async def test_an_answer_that_never_completes_ends() -> None:
    message, said = _chat()
    backend = _Backend({**NOTHING, "state": "pending"})
    await _ask(message, backend)
    assert len(backend.asked) == handlers.POLL_ATTEMPTS
    assert said[-1] == msg_artist(NOTHING)


async def test_a_refusal_is_shown_unless_the_card_says_something() -> None:
    message, said = _chat()
    await _ask(message, _Backend(refused(404, "artist_not_found")))
    assert said == ["⚠️ There is no such artist"]

    message, said = _chat()
    partial = {**KINO, "state": "pending", "similar": []}
    await _ask(message, _Backend(partial, RuntimeError("down")))
    assert said == [msg_artist(partial)]


async def test_a_button_sends_a_card_of_its_own() -> None:
    message, said = _chat()
    backend = _Backend(KINO)

    async def tap(data: str) -> Any:
        callback = SimpleNamespace(
            data=data,
            message=message,
            from_user=SimpleNamespace(id=9),
            answer=AsyncMock(),
        )
        await handlers.on_artist_button(
            callback,  # type: ignore[arg-type]
            backend,  # type: ignore[arg-type]
            SimpleNamespace(mini_app_url=""),  # type: ignore[arg-type]
            BotRegistry(),
        )
        return callback.answer.await_args

    assert (await tap(f"art:m:{MBID}")).args == ()
    assert backend.asked == [(9, {"mbid": MBID})] and said == [msg_artist(KINO)]
    assert (await tap("art:m:x")).kwargs == {"show_alert": True}
