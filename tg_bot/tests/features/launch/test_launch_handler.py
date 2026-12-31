"""Unit tests for the Mini App launch feature."""

import pytest
from aiogram.types import InlineKeyboardMarkup

from app.config import Settings
from app.features.launch.handlers import (
    cmd_library,
    on_start_library,
    reply_launch,
)
from app.features.launch.keyboards import build_launch_keyboard
from app.features.launch.messages import (
    msg_library_open,
    msg_mini_app_not_configured,
)

URL = "https://ownify.example.ngrok.app"


class FakeMessage:
    """Minimal message double recording replies."""

    def __init__(self) -> None:
        self.answers: list[tuple[str, InlineKeyboardMarkup | None]] = []

    async def answer(
        self, text: str, reply_markup: InlineKeyboardMarkup | None = None
    ) -> None:
        self.answers.append((text, reply_markup))


def _settings(mini_app_url: str) -> Settings:
    return Settings(mini_app_url=mini_app_url, _env_file=None)  # type: ignore[call-arg]


def _web_app_url(markup: InlineKeyboardMarkup | None) -> str | None:
    if markup is None:
        return None
    button = markup.inline_keyboard[0][0]
    return button.web_app.url if button.web_app is not None else None


# ------------------------------------------------------------------ keyboard


def test_build_launch_keyboard_carries_web_app_button() -> None:
    markup = build_launch_keyboard(URL)
    assert isinstance(markup, InlineKeyboardMarkup)
    assert len(markup.inline_keyboard) == 1
    button = markup.inline_keyboard[0][0]
    assert button.text == "📚 Open Library"
    assert button.web_app is not None
    assert button.web_app.url == URL


# ------------------------------------------------------------------ handlers


@pytest.mark.asyncio
async def test_library_command_with_url_replies_launch_keyboard() -> None:
    message = FakeMessage()
    await cmd_library(message, _settings(URL))  # type: ignore[arg-type]
    assert message.answers == [(msg_library_open(), build_launch_keyboard(URL))]
    assert _web_app_url(message.answers[0][1]) == URL


@pytest.mark.asyncio
async def test_library_command_without_url_replies_not_configured() -> None:
    message = FakeMessage()
    await cmd_library(message, _settings(""))  # type: ignore[arg-type]
    assert message.answers == [(msg_mini_app_not_configured(), None)]


@pytest.mark.asyncio
async def test_library_command_whitespace_url_replies_not_configured() -> None:
    message = FakeMessage()
    await cmd_library(message, _settings("   "))  # type: ignore[arg-type]
    assert message.answers == [(msg_mini_app_not_configured(), None)]


@pytest.mark.asyncio
async def test_deep_link_payload_library_replies_launch_keyboard() -> None:
    message = FakeMessage()
    await on_start_library(message, _settings(URL))  # type: ignore[arg-type]
    assert message.answers == [(msg_library_open(), build_launch_keyboard(URL))]


@pytest.mark.asyncio
async def test_deep_link_payload_library_without_url_replies_not_configured() -> None:
    message = FakeMessage()
    await on_start_library(message, _settings(""))  # type: ignore[arg-type]
    assert message.answers == [(msg_mini_app_not_configured(), None)]


@pytest.mark.asyncio
async def test_reply_launch_is_shared_by_both_entry_points() -> None:
    message = FakeMessage()
    await reply_launch(message, _settings(URL))
    assert message.answers == [(msg_library_open(), build_launch_keyboard(URL))]
