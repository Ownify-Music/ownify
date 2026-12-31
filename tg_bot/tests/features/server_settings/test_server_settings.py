"""The settings of the server: screens, taps and extension sections."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import InlineKeyboardMarkup, Message
from tests.contract import check_response
from tests.refusals import refused

from app.core.callbacks import decode_server, encode_server
from app.core.settings_kit import ServerSection, server_back
from app.extensions import BotRegistry, ExtensionError
from app.features.server_settings.handlers import on_server_tap
from app.features.server_settings.limits import limit_screen, limits_screen
from app.features.server_settings.screens import (
    interface_screen,
    language_screen,
    main_screen,
    parse_change,
)
from app.features.settings.handlers import _more_rows

_ENV = {
    "lyrics_translation_enabled": True,
    "lyrics_target_language": "",
    "lyrics_mode": "translated",
    "lyrics_cjk_romanize": False,
    "interface_default_language": "en",
    "user_max_requests_per_day": 0,
    "user_max_active_requests": 0,
    "user_max_llm_tokens_per_day": 50_000,
}


def _settings(**changed: Any) -> dict[str, Any]:
    return check_response(
        "GET",
        "/api/v1/server-settings",
        {"values": {**_ENV, **changed}, "defaults": _ENV, "customized": list(changed)},
    )


def _data(markup: InlineKeyboardMarkup) -> list[str]:
    return [str(b.callback_data) for row in markup.inline_keyboard for b in row]


def test_codec() -> None:
    assert decode_server(encode_server("mode", "bilingual")) == ("mode", "bilingual")
    assert decode_server("set:mode:bilingual") is None
    assert decode_server("srv:mode") is None


@pytest.mark.parametrize(
    ("key", "value", "expected"),
    [
        ("tr", "0", {"lyrics_translation_enabled": False}),
        ("rom", "-", {"lyrics_cjk_romanize": None}),
        ("mode", "bilingual", {"lyrics_mode": "bilingual"}),
        ("lang", "ui", {"lyrics_target_language": ""}),
        ("lang", "fr", {"lyrics_target_language": "fr"}),
        ("ui", "pt-br", {"interface_default_language": "pt-BR"}),
        ("ui", "sv", None),
        ("req", "20", {"user_max_requests_per_day": 20}),
        ("act", "0", {"user_max_active_requests": 0}),
        ("tok", "-", {"user_max_llm_tokens_per_day": None}),
        ("tok", "7", None),
        ("mode", "loud", None),
        ("tr", "yes", None),
        ("token", "x", None),
    ],
)
def test_parse_change(key: str, value: str, expected: dict[str, Any] | None) -> None:
    assert parse_change(key, value) == expected


def test_the_main_screen() -> None:
    text, keyboard = main_screen(_settings(lyrics_cjk_romanize=True))
    assert "🌐 Translation: on · <i>default</i>" in text
    assert "🗣 Language: as the interface" in text
    assert "🈁 Romanize CJK: on\n" in text
    data = _data(keyboard)
    # back to what .env says leaves nothing changed
    assert {"srv:tr:0", "srv:rom:-", "srv:mode:bilingual", "set:menu:main"} <= set(data)


def test_the_menus_mark_the_value_and_lead_back() -> None:
    for screen in (language_screen, interface_screen):
        _, keyboard = screen(_settings(), 1)
        marked = [
            b.text for r in keyboard.inline_keyboard for b in r if b.text[:1] == "•"
        ]
        assert len(marked) == 1
        assert _data(keyboard)[-1] == "srv:menu:main"
        assert all(decode_server(item) for item in _data(keyboard))


def test_the_limits() -> None:
    text, keyboard = limits_screen(_settings(user_max_requests_per_day=20))
    assert "Requests a day: 20\n" in text
    assert "Requests at once: no limit · <i>default</i>" in text
    assert "Translation tokens a day: 50,000" in text
    assert _data(keyboard) == [
        "srv:menu:req",
        "srv:menu:act",
        "srv:menu:tok",
        "srv:menu:usd",
        "srv:menu:main",
    ]
    budgets = _settings(llm_daily_budget_usd=2.5)
    assert (
        "For the whole server:\nModel budget a day: $2.50" in limits_screen(budgets)[0]
    )
    _, choice = limit_screen(budgets, "usd")
    # an amount of .env that no button has
    assert not any("•" in b.text for row in choice.inline_keyboard for b in row)
    assert parse_change("usd", "5") == {"llm_daily_budget_usd": 5}
    _, choice = limit_screen(_settings(), "tok")
    chosen = [b.text for row in choice.inline_keyboard for b in row if "•" in b.text]
    assert chosen == ["• 50,000"]
    assert _data(choice)[-2:] == ["srv:tok:-", "srv:menu:limits"]


def _tap(data: str) -> Any:
    message = MagicMock(spec=Message)
    message.edit_text = AsyncMock()
    return SimpleNamespace(
        data=data,
        from_user=SimpleNamespace(id=7),
        message=message,
        answer=AsyncMock(),
    )


def _backend(**changed: Any) -> Any:
    settings = _settings(**changed)
    return SimpleNamespace(
        get_server_settings=AsyncMock(return_value=_settings()),
        update_server_settings=AsyncMock(return_value=settings),
    )


async def test_a_tap_changes_the_setting_and_redraws() -> None:
    callback, backend = _tap("srv:tr:0"), _backend(lyrics_translation_enabled=False)
    await on_server_tap(callback, backend)
    backend.update_server_settings.assert_awaited_once_with(
        7, {"lyrics_translation_enabled": False}
    )
    assert "Translation: off" in callback.message.edit_text.await_args.args[0]


@pytest.mark.parametrize("data", ["srv:menu:nowhere", "srv:mode:loud", "srv:x"])
async def test_an_unknown_tap_changes_nothing(data: str) -> None:
    callback, backend = _tap(data), _backend()
    await on_server_tap(callback, backend)
    backend.update_server_settings.assert_not_awaited()
    assert callback.answer.await_args.kwargs["show_alert"] is True


async def test_somebody_who_is_no_administrator_is_told_so() -> None:
    callback, backend = _tap("srv:menu:main"), _backend()
    backend.get_server_settings.side_effect = refused(403, "admin_only")
    await on_server_tap(callback, backend)
    assert callback.answer.await_args.kwargs["show_alert"] is True
    callback.message.edit_text.assert_not_awaited()


async def _section_screen(settings: Any, client: Any) -> Any:
    return "Order", InlineKeyboardMarkup(inline_keyboard=[server_back()])


SECTION = ServerSection(
    menu="order",
    button="server-button",
    keys=frozenset({"up"}),
    screen=_section_screen,
    change=lambda key, value, settings: {"order": value},
)


async def test_a_section_of_an_extension() -> None:
    registry = BotRegistry()
    registry.add_server_section(SECTION)
    with pytest.raises(ExtensionError):
        registry.add_server_section(SECTION)

    assert "srv:menu:order" in _data(main_screen(_settings(), [SECTION])[1])
    callback, backend = _tap("srv:up:a"), _backend()
    await on_server_tap(callback, backend, registry)
    backend.update_server_settings.assert_awaited_once_with(7, {"order": "a"})
    assert callback.message.edit_text.await_args.args[0] == "Order"


async def test_only_administrators_get_the_button() -> None:
    for admin in (True, False):
        access: Any = SimpleNamespace(is_admin=AsyncMock(return_value=admin))
        rows = await _more_rows(None, access, MagicMock(), 7)
        assert [b.callback_data for row in rows for b in row] == (
            ["srv:menu:main"] if admin else []
        )
