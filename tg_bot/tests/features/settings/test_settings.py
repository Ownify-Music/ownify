"""Tests for `/settings`: codec, parsing, screens, keyboards and handlers."""

import json
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from aiogram.filters import CommandObject
from aiogram.types import InlineKeyboardMarkup, Message
from tests.contract import check_response
from tests.refusals import DISABLED, DISABLED_TEXT

from app.core.backend_client import BackendClient
from app.core.callbacks import CALLBACK_DATA_MAX_BYTES, decode_setting, encode_setting
from app.core.settings_kit import SettingsSection, setting_button
from app.features.settings.handlers import _screen, on_settings, on_settings_tap
from app.features.settings.keyboards import (
    build_interface_menu,
    build_language_menu,
    build_messages_menu,
    build_mode_menu,
    build_settings_main,
)
from app.features.settings.messages import msg_settings, msg_settings_saved
from app.features.settings.options import parse_change

_DEFAULTS = {
    "translation": "auto",
    "target_language": "ru",
    "lyrics_mode": "translated",
    "cjk_romanize": False,
    "theme": "system",
    "interface_language": "en",
    "weekly_album": True,
    "notify_lyrics": True,
    "notify_scans": True,
    "quiet_hours": "off",
}


def _settings(
    customized: dict[str, Any] | None = None, locked: dict[str, str] | None = None
) -> dict[str, Any]:
    values = {**_DEFAULTS, **(customized or {})}
    if locked and "translation" in locked:
        values["translation"] = "off"
    return check_response(
        "GET",
        "/api/v1/settings",
        {
            "values": values,
            "defaults": dict(_DEFAULTS),
            "customized": sorted(customized or {}),
            "locked": locked or {},
            "recent_languages": ["ru"],
        },
    )


def _callbacks(markup: InlineKeyboardMarkup) -> list[str]:
    return [str(b.callback_data) for row in markup.inline_keyboard for b in row]


# ─── Codec and parsing ───────────────────────────────────────────────────────


def test_setting_codec_round_trip() -> None:
    assert encode_setting("lang", "de") == "set:lang:de"
    assert decode_setting("set:lang:de") == ("lang", "de")
    assert decode_setting("set:ratio:0.3") == ("ratio", "0.3")
    assert decode_setting("set:menu:pl") == ("menu", "pl")
    assert decode_setting("set:lang:-") == ("lang", "-")
    for bad in ("set:lang", "set::x", "set:LANG:de", "lang:x:de", "set:lang:<b>"):
        assert decode_setting(bad) is None


@pytest.mark.parametrize(
    ("key", "value", "expected"),
    [
        ("tr", "manual", {"translation": "manual"}),
        ("tr", "-", {"translation": None}),
        ("lang", "fr", {"target_language": "fr"}),
        ("mode", "bilingual", {"lyrics_mode": "bilingual"}),
        ("rom", "1", {"cjk_romanize": True}),
        ("rom", "0", {"cjk_romanize": False}),
        ("week", "0", {"weekly_album": False}),
        ("week", "-", {"weekly_album": None}),
        ("week", "on", None),
        ("nlyrics", "0", {"notify_lyrics": False}),
        ("quiet", "23-08", {"quiet_hours": "23-08"}),
        ("quiet", "off", {"quiet_hours": "off"}),
        ("quiet", "08-08", None),
        ("quiet", "24-08", None),
        ("theme", "dark", {"theme": "dark"}),
        ("ui", "ru", {"interface_language": "ru"}),
        ("ui", "-", {"interface_language": None}),
        ("ui", "xx", None),
        ("tr", "always", None),
        ("lang", "french", None),
        ("volume", "11", None),
    ],
)
def test_parse_change(key: str, value: str, expected: dict[str, Any] | None) -> None:
    assert parse_change(key, value) == expected


# ─── Screens and keyboards ───────────────────────────────────────────────────


def test_main_screen_marks_defaults() -> None:
    text = msg_settings(_settings({"target_language": "de", "theme": "dark"}))

    assert "🌐 Translation: automatic · <i>default</i>" in text
    assert "🗣 Language: 🇩🇪 German\n" in text
    assert "🎨 Mini App theme: dark" in text
    assert "🎨 Mini App theme: dark · " not in text
    assert "Playlists" not in text


def test_locked_translation_has_its_reason_and_no_button() -> None:
    settings = _settings(locked={"translation": "translation_disabled"})

    text = msg_settings(settings)
    data = _callbacks(build_settings_main(settings))

    assert "🌐 Translation: off — Translation is disabled on this server" in text
    assert not any(item.startswith("set:tr:") for item in data)


def test_toggles_return_to_the_default_with_a_dash() -> None:
    to_manual = _callbacks(build_settings_main(_settings()))
    back_to_auto = _callbacks(build_settings_main(_settings({"translation": "manual"})))

    assert "set:tr:manual" in to_manual
    assert "set:tr:-" in back_to_auto
    assert "set:rom:1" in to_manual
    assert "set:rom:-" in _callbacks(
        build_settings_main(_settings({"cjk_romanize": True}))
    )


def test_the_messages_menu() -> None:
    settings = _settings({"weekly_album": False, "quiet_hours": "21-06"})
    markup = build_messages_menu(settings)
    texts = [button.text for row in markup.inline_keyboard for button in row]

    assert "🌙 Quiet hours: 21:00–06:00\n" in msg_settings(settings)
    assert "🌙 Quiet hours: off · <i>default</i>" in msg_settings(_settings())
    assert "set:menu:msg" in _callbacks(build_settings_main(settings))
    assert "✅ Library scans" in texts
    assert "▫️ Album of the week" in texts
    # hours that were chosen in the Mini App are among the presets
    assert "• 21:00–06:00" in texts
    assert {"set:nscans:0", "set:week:-", "set:quiet:23-08"} <= set(_callbacks(markup))

    # off for the whole server: not a setting
    locked = _settings(locked={"weekly_album": "weekly_album_disabled"})
    assert not any(
        item.startswith("set:week:") for item in _callbacks(build_messages_menu(locked))
    )


def test_every_button_fits_and_decodes() -> None:
    settings = _settings()
    for build in (
        build_settings_main,
        build_language_menu,
        build_messages_menu,
        build_mode_menu,
        build_interface_menu,
    ):
        for data in _callbacks(build(settings)):
            assert len(data.encode()) <= CALLBACK_DATA_MAX_BYTES
            assert decode_setting(data) is not None, data


def test_sub_menus_mark_the_current_value() -> None:
    settings = _settings({"target_language": "de"})

    language_texts = [
        b.text for row in build_language_menu(settings).inline_keyboard for b in row
    ]

    assert language_texts[0] == "• 🇩🇪 German"
    assert language_texts[1] == "🇷🇺 Russian"


def test_a_long_list_is_turned_in_pages() -> None:
    settings = _settings()

    first, last = build_language_menu(settings), build_language_menu(settings, 3)

    assert all(len(row) <= 2 for row in first.inline_keyboard)
    assert "set:menu:lang.2" in _callbacks(first)
    assert "set:menu:lang.0" not in _callbacks(first)
    assert "set:menu:lang.2" in _callbacks(last)
    assert "set:menu:lang.4" not in _callbacks(last)
    # a page that is gone opens the last one
    assert _callbacks(build_language_menu(settings, 9)) == _callbacks(last)


def test_the_interface_menu_marks_what_the_user_chose() -> None:
    def marked(settings: dict[str, Any]) -> list[str]:
        rows = build_interface_menu(settings).inline_keyboard
        return [b.text for row in rows for b in row if b.text.startswith("•")]

    assert marked(_settings()) == ["• As in Telegram", "• 📱 As on the device"]
    chosen = _settings({"interface_language": "ru", "theme": "dark"})
    assert marked(chosen) == ["• Русский", "• 🌙 Dark"]
    assert "🌍 Interface: Русский\n" in msg_settings(chosen)
    assert "🌍 Interface: English · <i>as in Telegram</i>" in msg_settings(_settings())


# ─── Handlers ────────────────────────────────────────────────────────────────


class _Backend:
    def __init__(self, exc: Exception | None = None) -> None:
        self.exc = exc
        self.gets: list[int] = []
        self.updates: list[tuple[int, dict[str, Any]]] = []

    async def get_settings(self, telegram_user_id: int) -> dict[str, Any]:
        self.gets.append(telegram_user_id)
        return _settings()

    async def update_settings(
        self, telegram_user_id: int, changes: dict[str, Any]
    ) -> dict[str, Any]:
        self.updates.append((telegram_user_id, changes))
        if self.exc is not None:
            raise self.exc
        return _settings({key: value for key, value in changes.items() if value})


class _Callback:
    def __init__(self, data: str, user_id: int = 7) -> None:
        self.data = data
        self.from_user = SimpleNamespace(id=user_id)
        self.message = MagicMock(spec=Message)
        self.message.edit_text = AsyncMock()
        self.answers: list[tuple[str | None, bool]] = []

    async def answer(self, text: str | None = None, show_alert: bool = False) -> None:
        self.answers.append((text, show_alert))


def _command_message(user_id: int = 7) -> Any:
    return SimpleNamespace(from_user=SimpleNamespace(id=user_id), answer=AsyncMock())


@pytest.mark.asyncio
async def test_settings_command_shows_the_main_screen() -> None:
    backend = _Backend()
    message = _command_message()

    await on_settings(message, CommandObject(command="settings"), backend)  # type: ignore[arg-type]

    assert backend.gets == [7]
    text = message.answer.await_args.args[0]
    assert text.startswith("⚙️ <b>Settings</b>")
    assert isinstance(
        message.answer.await_args.kwargs["reply_markup"], InlineKeyboardMarkup
    )


@pytest.mark.asyncio
async def test_settings_language_command_sets_any_code() -> None:
    backend = _Backend()
    message = _command_message()

    await on_settings(
        message,
        CommandObject(command="settings", args="language fr"),
        backend,  # type: ignore[arg-type]
    )

    assert backend.updates == [(7, {"target_language": "fr"})]


@pytest.mark.asyncio
async def test_settings_language_command_without_a_code_shows_usage() -> None:
    backend = _Backend()
    message = _command_message()

    await on_settings(
        message,
        CommandObject(command="settings", args="language"),
        backend,  # type: ignore[arg-type]
    )

    assert backend.updates == []
    assert "Usage" in message.answer.await_args.args[0]


@pytest.mark.asyncio
async def test_a_tap_changes_the_setting_as_the_tapper_and_redraws() -> None:
    backend = _Backend()
    callback = _Callback("set:theme:dark", user_id=42)

    await on_settings_tap(callback, backend)  # type: ignore[arg-type]

    assert backend.updates == [(42, {"theme": "dark"})]
    assert callback.answers == [(msg_settings_saved(), False)]
    text = callback.message.edit_text.await_args.args[0]
    assert "🎨 Mini App theme: dark" in text


@pytest.mark.asyncio
async def test_a_new_interface_language_is_seen_at_once() -> None:
    callback = _Callback("set:ui:ru")

    await on_settings_tap(callback, _Backend())  # type: ignore[arg-type]

    assert callback.answers == [("✅ Сохранено", False)]
    assert "Интерфейс: Русский" in callback.message.edit_text.await_args.args[0]


@pytest.mark.asyncio
async def test_a_menu_tap_opens_the_sub_menu() -> None:
    backend = _Backend()
    callback = _Callback("set:menu:lang")

    await on_settings_tap(callback, backend)  # type: ignore[arg-type]

    assert backend.gets == [7]
    markup = callback.message.edit_text.await_args.kwargs["reply_markup"]
    assert "set:lang:de" in _callbacks(markup)


@pytest.mark.asyncio
async def test_a_locked_setting_alerts_with_the_reason() -> None:
    backend = _Backend(DISABLED)
    callback = _Callback("set:tr:manual")

    await on_settings_tap(callback, backend)  # type: ignore[arg-type]

    assert callback.answers == [(DISABLED_TEXT, True)]
    callback.message.edit_text.assert_not_awaited()


@pytest.mark.asyncio
async def test_invalid_taps_never_reach_the_backend() -> None:
    backend = _Backend()
    for data in ("set:ratio:0.3", "set:menu:pl", "set:menu:nope", "set:x"):
        callback = _Callback(data)
        await on_settings_tap(callback, backend)  # type: ignore[arg-type]
        assert callback.answers == [("Invalid selection", True)]
    assert backend.updates == []
    assert backend.gets == []


@pytest.mark.asyncio
async def test_client_sends_the_acting_user() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json=_settings())

    client = BackendClient("http://backend:8000", "token")
    client._client = httpx.AsyncClient(
        base_url="http://backend:8000",
        headers={"X-Internal-Token": "token"},
        transport=httpx.MockTransport(handler),
    )
    try:
        await client.get_settings(7)
        await client.update_settings(7, {"theme": None})
    finally:
        await client.aclose()

    assert captured[0].method == "GET"
    assert captured[0].url.path == "/api/v1/settings"
    assert captured[0].url.params["telegram_user_id"] == "7"
    assert captured[1].method == "PATCH"
    assert json.loads(captured[1].content) == {"telegram_user_id": 7, "theme": None}


async def test_a_section_of_an_extension_with_long_labels() -> None:
    """The label is a text id; rows that do not fit are continued below."""
    labels = ["a" * 20, "b" * 20, "c" * 20]
    section = SettingsSection(
        menu="demo",
        button="settings-mode-button",
        keys={},
        summary=lambda _values, mark: f"Demo{mark('demo')}",
        text=lambda: "Demo",
        keyboard=lambda _settings: InlineKeyboardMarkup(
            inline_keyboard=[[setting_button(text, "demo", "1") for text in labels]]
        ),
        parse=lambda _key, _value: None,
    )
    assert "Demo · <i>default</i>" in msg_settings(_settings(), [section])
    main = build_settings_main(_settings(), [section])
    assert [button.text for button in main.inline_keyboard[-1]] == [
        "🔔 Messages",
        "📝 Lyrics",
        "🌍 Interface",
    ]

    screen = _screen("demo", (section,))
    assert screen is not None
    rows = screen[1](_settings()).inline_keyboard
    assert [[button.text for button in row] for row in rows] == [labels[:2], labels[2:]]
