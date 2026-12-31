"""The bot's texts inside Telegram, against a fake Bot API behind a real ``Bot``."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from typing import Any

import pytest
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.types import User

from app.core import telegram_profile
from app.core.backend_client import BackendError
from app.core.middlewares.locale import LocaleCache
from app.core.telegram_profile import COMMANDS, TelegramProfile, telegram_languages
from app.core.texts import catalogs

URL = "https://music.example"
LANGUAGES = len(catalogs().locales)
# commands, description and short description of every language
TEXTS = 3 * LANGUAGES


class _Telegram(BaseSession):
    """Keeps what ``setMy…`` wrote and answers ``getMy…`` with it."""

    def __init__(self) -> None:
        super().__init__()
        self.commands: dict[str | None, list[dict[str, str]]] = {}
        self.texts: dict[tuple[str, str | None], str] = {}
        self.buttons: dict[int | None, dict[str, Any]] = {}
        self.writes: list[str] = []
        self.refusals: dict[str, list[dict[str, Any]]] = {}

    async def make_request(
        self, bot: Bot, method: Any, timeout: int | None = None
    ) -> Any:
        name = method.__api_method__
        if self.refusals.get(name):
            body = {"ok": False, **self.refusals[name].pop(0)}
        else:
            body = {"ok": True, "result": self._answer(name, method)}
        code = body.get("error_code", 200)
        return self.check_response(bot, method, code, json.dumps(body)).result

    def _answer(self, name: str, method: Any) -> Any:
        if name.startswith("set"):
            self.writes.append(name)
        code = getattr(method, "language_code", None)
        match name:
            case "getMyCommands":
                return self.commands.get(code, [])
            case "setMyCommands":
                self.commands[code] = [
                    {"command": c.command, "description": c.description}
                    for c in method.commands
                ]
            case "getMyDescription" | "getMyShortDescription":
                key = "description" if name == "getMyDescription" else SHORT
                return {key: self.texts.get((key, code), "")}
            case "setMyDescription":
                self.texts["description", code] = method.description
            case "setMyShortDescription":
                self.texts[SHORT, code] = method.short_description
            case "getChatMenuButton":
                return self.buttons.get(method.chat_id, {"type": "commands"})
            case "setChatMenuButton":
                button = method.menu_button.model_dump(exclude_none=True)
                if "web_app" in button:  # Telegram completes the address
                    button["web_app"]["url"] += "/"
                self.buttons[method.chat_id] = button
        return True

    async def close(self) -> None: ...

    async def stream_content(
        self, *_args: Any, **_kwargs: Any
    ) -> AsyncGenerator[bytes]:  # type: ignore[override]
        yield b""


SHORT = "short_description"


class _Backend:
    def __init__(self, locales: dict[int, str]) -> None:
        self.locales = locales
        self.names: list[str] = []

    async def report_bot(self, username: str) -> None:
        self.names.append(username)

    async def get_settings(self, user_id: int) -> dict[str, Any]:
        if user_id not in self.locales:
            raise BackendError(None, "down")
        return {"values": {"interface_language": self.locales[user_id]}}


def _profile(telegram: _Telegram, **kwargs: Any) -> TelegramProfile:
    options: dict[str, Any] = {
        "commands": {},
        "user_ids": (7, 8),
        "mini_app_url": URL,
        **kwargs,
    }
    backend = options.pop("backend", _Backend({7: "ru", 8: "en"}))
    bot = Bot("1:x", session=telegram)
    # what the bot has learned of itself before it writes its texts
    bot._me = User(id=1, is_bot=True, first_name="O", username="ownify_bot")
    return TelegramProfile(bot, backend, **options)


async def _settle(profile: TelegramProfile) -> None:
    while profile._tasks:
        await asyncio.gather(*profile._tasks)


async def test_every_language_is_registered() -> None:
    telegram = _Telegram()

    await _profile(telegram, commands={"extra": "scan-command"}).publish()

    menu = {c["command"]: c["description"] for c in telegram.commands["ru"]}
    assert list(menu) == [*COMMANDS, "extra"]
    assert menu["history"] == "Недавние запросы"
    assert menu["lyrics"].startswith("<id> <трек>")
    english = {c["command"]: c["description"] for c in telegram.commands[None]}
    assert english["history"] != menu["history"]
    assert "Ownify заботится" in telegram.texts["description", "ru"]
    assert "Ownify looks after" in telegram.texts["description", None]
    assert telegram.texts[SHORT, "ru"].startswith("Ваша музыкальная")
    assert len(telegram.commands) == LANGUAGES


async def test_a_second_start_writes_nothing() -> None:
    telegram = _Telegram()
    await _profile(telegram).publish()
    # three buttons: of two users and of every other chat
    assert len(telegram.writes) == TEXTS + 3
    telegram.writes.clear()

    await _profile(telegram).publish()
    assert telegram.writes == []

    telegram.texts["description", "ru"] = "written by hand"
    await _profile(telegram).publish()
    assert telegram.writes == ["setMyDescription"]


def test_codes_have_two_letters(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        catalogs(),
        "directions",
        dict.fromkeys(("en", "ru", "pt-BR", "zh-Hans", "pt-PT"), "ltr"),
    )
    assert telegram_languages() == {
        "en": None,
        "ru": "ru",
        "pt-BR": "pt",
        "zh-Hans": "zh",
    }


async def test_a_flood_wait_is_slept_through(monkeypatch: pytest.MonkeyPatch) -> None:
    telegram, naps = _Telegram(), []

    async def _sleep(seconds: float) -> None:
        naps.append(seconds)

    monkeypatch.setattr(telegram_profile.asyncio, "sleep", _sleep)
    flood = {
        "error_code": 429,
        "description": "Too Many Requests: retry after 40",
        "parameters": {"retry_after": 40},
    }
    telegram.refusals = {"setMyCommands": [flood, flood], "getMyDescription": [flood]}

    await _profile(telegram).publish()

    assert naps == [40, 40, 40]
    assert len(telegram.writes) == TEXTS + 3


async def test_a_failure_does_not_stop_the_rest(
    caplog: pytest.LogCaptureFixture,
) -> None:
    telegram = _Telegram()
    refused = {"error_code": 400, "description": "Bad Request: chat not found"}
    telegram.refusals = {
        "setChatMenuButton": [refused],
        "getMyShortDescription": [refused],
    }

    with caplog.at_level(logging.WARNING):
        await _profile(telegram).publish()

    assert len(telegram.writes) == TEXTS + 3 - 2
    assert [r.levelname for r in caplog.records] == ["WARNING"] * 2
    assert "chat not found" in caplog.text


# ─── Menu button ──────────────────────────────────────────────────────────────


async def test_the_backend_learns_the_name_of_the_bot() -> None:
    backend = _Backend({7: "ru", 8: "en"})
    await _profile(_Telegram(), backend=backend).publish()
    assert backend.names == ["ownify_bot"]


def _label(telegram: _Telegram, chat_id: int | None) -> str:
    return telegram.buttons[chat_id]["text"]


async def test_the_button_is_in_the_language_of_each_user() -> None:
    telegram = _Telegram()
    # the backend cannot tell the language of user 9
    await _profile(telegram, user_ids=(7, 8, 9)).publish()

    assert _label(telegram, 7) == "📚 Библиотека"
    assert _label(telegram, 8) == _label(telegram, None) == "📚 Library"
    assert telegram.buttons[7]["web_app"]["url"] == f"{URL}/"
    assert 9 not in telegram.buttons


async def test_the_button_follows_a_new_language() -> None:
    telegram = _Telegram()
    profile = _profile(telegram)
    await profile.publish()
    telegram.writes.clear()
    cache = LocaleCache()
    cache.on_change = profile.language_changed

    cache.store(7, "ru", "ru")  # the first message after the start
    await _settle(profile)
    assert telegram.writes == []

    cache.refresh(7, "en")
    cache.refresh(7, "en")
    await _settle(profile)
    assert telegram.writes == ["setChatMenuButton"]
    assert _label(telegram, 7) == "📚 Library"


async def test_without_a_mini_app_the_ordinary_menu_comes_back() -> None:
    telegram = _Telegram()
    await _profile(telegram).publish()

    await _profile(telegram, mini_app_url="").publish()
    assert {button["type"] for button in telegram.buttons.values()} == {"default"}

    telegram.writes.clear()
    await _profile(telegram, mini_app_url="").publish()
    assert telegram.writes == []


async def test_closing_stops_the_work() -> None:
    telegram = _Telegram()
    flood = {
        "error_code": 429,
        "description": "Too Many Requests",
        "parameters": {"retry_after": 3600},
    }
    telegram.refusals = {"getMyCommands": [flood]}
    profile = _profile(telegram)

    profile.start()
    await asyncio.sleep(0.01)
    await asyncio.wait_for(profile.aclose(), timeout=1)

    assert telegram.commands == {}
