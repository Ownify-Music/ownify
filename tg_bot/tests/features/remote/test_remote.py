"""The containers of the modules: a card's actions and their settings."""

from __future__ import annotations

import copy
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from tests.contract import check_response
from tests.rendering import LOCALES, check_html, complete_texts, labels

from app.core.backend_client import BackendError
from app.core.callbacks import CALLBACK_DATA_MAX_BYTES
from app.core.remote_extensions import (
    CACHE_SECONDS,
    RemoteContainers,
    card_rows,
    decode_card,
    opened_rows,
    settings_rows,
    with_rows,
)
from app.core.texts import t
from app.features.remote.handlers import on_card_tap, on_settings_tap
from app.features.remote.settings_menu import menu_keyboard, menu_text
from app.internal_api.delivery import Delivery
from app.internal_api.envelope import NotifyEnvelope
from app.internal_api.messages import core_kinds

RID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"
USER = 42


def _action(name: str, *targets: str) -> dict[str, Any]:
    return {"id": name, "label": name.title(), "targets": [*targets], "icon": "radar"}


DEMO: dict[str, Any] = {
    "name": "demo",
    "title": "Demo <1>",
    "settings": [
        {
            "key": "loud",
            "type": "boolean",
            "label": "Loud",
            "value": True,
            "default": True,
            "options": [],
        },
        {
            "key": "mood",
            "type": "select",
            "label": "Mood",
            "value": "calm",
            "default": "calm",
            "options": [
                {"value": "calm", "label": "Calm"},
                {"value": "wild", "label": "Wild & free"},
            ],
        },
        {
            "key": "count",
            "type": "number",
            "label": "Songs",
            "value": 10,
            "default": 5,
            "options": [],
            "min": 1,
            "max": 10,
            "step": 1,
        },
    ],
    "actions": [_action("similar", "request", "album"), _action("cut", "track")],
}
PLAIN = {"name": "x" * 32, "title": "Plain", "settings": [], "actions": []}


def _both() -> list[dict[str, Any]]:
    return [copy.deepcopy(DEMO), copy.deepcopy(PLAIN)]


def _data(rows: list[list[InlineKeyboardButton]]) -> list[str]:
    found = [str(button.callback_data) for row in rows for button in row]
    assert all(len(item.encode()) <= CALLBACK_DATA_MAX_BYTES for item in found)
    return found


class _Backend:
    def __init__(self, items: list[dict[str, Any]]) -> None:
        self.items = items
        self.reads = 0
        self.started: list[tuple[Any, ...]] = []
        self.changes: list[tuple[Any, ...]] = []
        self.state = "running"
        self.error: BackendError | None = None

    async def list_remote_extensions(self, _user: int) -> dict[str, Any]:
        self.reads += 1
        if self.error:
            raise self.error
        return check_response("GET", "/api/v1/remote-extensions", {"items": self.items})

    async def start_remote_action(self, *call: Any) -> dict[str, Any]:
        self.started.append(call)
        return {"state": self.state}

    async def update_remote_settings(
        self, user: int, name: str, values: dict[str, Any]
    ) -> dict[str, Any]:
        self.changes.append((user, name, values))
        for field in self.items[0]["settings"]:
            if field["key"] in values:
                value = values[field["key"]]
                field["value"] = field["default"] if value is None else value
        return self.items[0]


def _tap(data: str, rows: list[list[InlineKeyboardButton]] | None = None) -> Any:
    card = MagicMock(spec=Message)
    card.reply_markup = InlineKeyboardMarkup(inline_keyboard=rows) if rows else None
    card.edit_reply_markup = AsyncMock()
    card.edit_text = AsyncMock()
    return SimpleNamespace(
        data=data,
        from_user=SimpleNamespace(id=USER),
        message=card,
        answer=AsyncMock(),
    )


def _alert(callback: Any) -> bool:
    return bool(callback.answer.await_args.kwargs.get("show_alert"))


# ─── The cache ───────────────────────────────────────────────────────────────


async def test_the_list_is_kept_for_a_minute() -> None:
    now, backend = [0.0], _Backend(_both())
    remotes = RemoteContainers(clock=lambda: now[0])

    for _ in range(3):
        assert len(await remotes.get(backend, USER)) == 2  # type: ignore[arg-type]
    assert backend.reads == 1
    now[0] = CACHE_SECONDS + 1
    await remotes.get(backend, USER)  # type: ignore[arg-type]
    remotes.forget(USER)
    await remotes.get(backend, USER)  # type: ignore[arg-type]
    await remotes.get(backend, USER, fresh=True)  # type: ignore[arg-type]
    assert backend.reads == 4

    backend.error = BackendError(None, "down")
    assert await remotes.get(backend, USER, fresh=True) == []  # type: ignore[arg-type]


# ─── The card ────────────────────────────────────────────────────────────────


def test_a_card_gets_at_most_one_button() -> None:
    assert card_rows([PLAIN], True, RID) == []
    [[only]] = card_rows(_both(), False, RID)
    assert only.text == "🧩 Similar"
    [[more]] = card_rows(_both(), True, RID)
    assert more.text == "🧩 More"
    assert decode_card(str(more.callback_data)) == ("m", True, RID, "")
    texts = [row[0].text for row in opened_rows(_both(), True, RID)]
    assert texts == ["🧩 Similar", "🧩 Cut", "‹ Back"]


async def test_more_opens_below_the_cards_own_buttons_and_closes() -> None:
    backend, remotes = _Backend(_both()), RemoteContainers()
    own = [InlineKeyboardButton(text="Translate", callback_data=f"tr:{RID}")]
    more = card_rows(_both(), True, RID)
    opening = _tap(_data(more)[0], [own, *more])

    await on_card_tap(opening, backend, remotes)  # type: ignore[arg-type]

    opened = opening.message.edit_reply_markup.await_args.kwargs["reply_markup"]
    assert labels(opened) == ["Translate", "🧩 Similar", "🧩 Cut", "‹ Back"]
    closing = _tap(_data(opened.inline_keyboard)[-1], opened.inline_keyboard)
    await on_card_tap(closing, backend, remotes)  # type: ignore[arg-type]
    closed = closing.message.edit_reply_markup.await_args.kwargs["reply_markup"]
    assert closed.inline_keyboard == [own, *more]


async def test_a_tap_starts_the_action_and_says_so() -> None:
    backend = _Backend(_both())
    data = _data(card_rows(_both(), False, RID))[0]

    callback = _tap(data)
    await on_card_tap(callback, backend, RemoteContainers())  # type: ignore[arg-type]

    assert backend.started == [
        (USER, "demo", "similar", {"kind": "request", "id": RID})
    ]
    assert callback.answer.await_args.args[0].startswith("🧩 Started")
    assert not _alert(callback)

    backend.state = "failed"  # a message has told it already
    callback = _tap(data)
    await on_card_tap(callback, backend, RemoteContainers())  # type: ignore[arg-type]
    assert callback.answer.await_args.args == (None,)


async def test_an_old_button_never_starts_another_action() -> None:
    old = _data(card_rows(_both(), False, RID))[0]
    changed = [{**DEMO, "actions": [_action("other", "request")]}]
    backend, callback = _Backend(changed), _tap(old, card_rows(_both(), False, RID))

    await on_card_tap(callback, backend, RemoteContainers())  # type: ignore[arg-type]

    assert backend.started == []
    assert _alert(callback)
    markup = callback.message.edit_reply_markup.await_args.kwargs["reply_markup"]
    assert labels(markup) == ["🧩 Other"]


@pytest.mark.parametrize(
    ("title", "expected"), [(None, ["🧩 Similar"]), ("Song", ["🧩 More"])]
)
async def test_the_final_card_offers_the_actions(
    title: str | None, expected: list[str]
) -> None:
    bot = MagicMock(edit_message_text=AsyncMock())
    envelope = NotifyEnvelope(
        type="lyrics_completed",
        request_id=RID,
        telegram_user_id=USER,
        payload={
            "telegram_chat_id": 1,
            "telegram_message_id": 2,
            "total_tracks": 1,
            "track_title": title,
        },
    )
    kind = core_kinds()["lyrics_completed"]

    for backend, wanted in ((_Backend(_both()), expected), (_Backend([]), None)):
        delivery = Delivery(bot, backend, remotes=RemoteContainers())  # type: ignore[arg-type]
        await delivery.send(envelope, kind)
        markup = bot.edit_message_text.await_args.kwargs["reply_markup"]
        assert (labels(markup) if markup else None) == wanted


def test_no_buttons_leave_no_keyboard() -> None:
    assert with_rows(None, []) is None


# ─── Settings ────────────────────────────────────────────────────────────────


def test_only_a_container_with_settings_has_a_button() -> None:
    [[button]] = settings_rows(_both())
    assert button.text == "🧩 Demo <1>"


@pytest.mark.parametrize("locale", LOCALES)
def test_the_menu_shows_values_and_choices(locale: str) -> None:
    with complete_texts(locale):
        check_html(menu_text(DEMO))
        texts = labels(menu_keyboard(DEMO))
    # ten is the most: no plus
    assert texts[:5] == ["✅ Loud", "• Calm", "Wild & free", "−", "Songs: 10"]
    assert len(texts) == 7


async def _settings_tap(backend: _Backend, data: str) -> Any:
    callback = _tap(data)
    await on_settings_tap(callback, backend, RemoteContainers())  # type: ignore[arg-type]
    return callback


async def test_a_value_changes_with_a_tap() -> None:
    backend = _Backend(_both())
    opened = await _settings_tap(backend, _data(settings_rows(_both()))[0])
    keyboard = opened.message.edit_text.await_args.kwargs["reply_markup"]
    loud, _calm, wild, minus, _count, reset, back = _data(keyboard.inline_keyboard)

    for data in (loud, wild, minus, reset):
        await _settings_tap(backend, data)

    assert [change[2] for change in backend.changes] == [
        {"loud": False},
        {"mood": "wild"},
        {"count": 9},
        {"loud": None, "mood": None, "count": None},
    ]
    assert back == "set:menu:main"


async def test_a_choice_that_is_gone_changes_nothing() -> None:
    wild = _data(menu_keyboard(DEMO).inline_keyboard)[2]
    changed = _both()
    changed[0]["settings"][1]["options"][1]["value"] = "loud"
    backend = _Backend(changed)

    for data in (wild, "rx:c:00000000", "rx:s:zz", "rx:s:00000000:1"):
        assert _alert(await _settings_tap(backend, data))
    assert backend.changes == []


async def test_a_refusal_of_the_backend_is_an_alert() -> None:
    backend = _Backend(_both())

    async def refuse(*_args: Any) -> dict[str, Any]:
        raise BackendError(503, "down", "extension_unavailable")

    backend.update_remote_settings = refuse  # type: ignore[method-assign]
    loud = _data(menu_keyboard(DEMO).inline_keyboard)[0]

    callback = await _settings_tap(backend, loud)

    assert _alert(callback)
    assert str(t("problem-extension_unavailable")) in callback.answer.await_args.args[0]
