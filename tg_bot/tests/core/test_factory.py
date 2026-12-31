"""Dispatcher-level routing tests: updates go through the real router order."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.session.base import BaseSession
from aiogram.methods import SendMessage, TelegramMethod
from aiogram.types import Chat, Message, Update, User

from app.config import Settings
from app.core.factory import create_bot
from app.core.messages import msg_start, msg_unknown_message
from app.core.texts import use_locale
from app.features.launch.keyboards import build_launch_keyboard
from app.features.launch.messages import msg_library_open

USER_ID = 7
URL = "https://ownify.example.ngrok.app"


class _RecordingSession(BaseSession):
    """Bot session that records API calls instead of reaching Telegram."""

    def __init__(self) -> None:
        super().__init__()
        self.sent: list[SendMessage] = []

    async def make_request(
        self, bot: Bot, method: TelegramMethod[Any], timeout: int | None = None
    ) -> Any:
        assert isinstance(method, SendMessage)
        self.sent.append(method)
        return Message(
            message_id=2,
            date=datetime.now(UTC),
            chat=Chat(id=USER_ID, type="private"),
            text=method.text,
        )

    async def stream_content(self, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError

    async def close(self) -> None:
        return None


def _update(text: str, language_code: str | None = None) -> Update:
    user = User(
        id=USER_ID, is_bot=False, first_name="Owner", language_code=language_code
    )
    return Update(
        update_id=1,
        message=Message(
            message_id=1,
            date=datetime.now(UTC),
            chat=Chat(id=USER_ID, type="private"),
            from_user=user,
            text=text,
        ),
    )


async def _dispatch(
    make_dispatcher: Any, text: str, language_code: str | None = None
) -> list[SendMessage]:
    settings = Settings(  # type: ignore[call-arg]
        _env_file=None, telegram_allowed_user_ids=[USER_ID], mini_app_url=URL
    )
    session = _RecordingSession()
    bot = Bot(token="42:TEST", session=session)
    dispatcher = make_dispatcher(settings)
    await dispatcher.feed_update(bot, _update(text, language_code), settings=settings)
    return session.sent


@pytest.mark.asyncio
async def test_start_library_deep_link_opens_the_mini_app(
    make_dispatcher: Any,
) -> None:
    sent = await _dispatch(make_dispatcher, "/start library")

    assert len(sent) == 1
    assert sent[0].text == msg_library_open()
    assert sent[0].reply_markup == build_launch_keyboard(URL)


@pytest.mark.asyncio
async def test_plain_start_still_greets(make_dispatcher: Any) -> None:
    sent = await _dispatch(make_dispatcher, "/start")

    assert [message.text for message in sent] == [msg_start()]


@pytest.mark.asyncio
async def test_start_with_another_payload_still_greets(make_dispatcher: Any) -> None:
    sent = await _dispatch(make_dispatcher, "/start unknown_ref")

    assert [message.text for message in sent] == [msg_start()]


def test_launch_router_precedes_start_and_the_fallback(make_dispatcher: Any) -> None:
    dispatcher = make_dispatcher(Settings(_env_file=None))  # type: ignore[call-arg]
    names = [sub_router.name for sub_router in dispatcher.sub_routers]
    assert names.index("launch") < names.index("start")
    assert names[-1] == "fallback"


@pytest.mark.asyncio
async def test_the_core_alone_points_an_unknown_message_to_help(
    make_dispatcher: Any,
) -> None:
    sent = await _dispatch(make_dispatcher, "https://music.example/album/abc")

    assert [message.text for message in sent] == [msg_unknown_message()]


def test_create_bot_without_proxy_connects_directly() -> None:
    bot = create_bot("123:abc")
    assert isinstance(bot.session, AiohttpSession)
    assert bot.session.proxy is None


@pytest.mark.parametrize(
    "proxy",
    ["socks5://user:pass@proxy.example:1080", "http://proxy.example:3128"],
)
def test_create_bot_routes_through_the_proxy(proxy: str) -> None:
    bot = create_bot("123:abc", proxy=proxy)
    assert bot.session.proxy == proxy


@pytest.mark.parametrize("proxy", ["tg://proxy?server=x", "proxy.example:1080"])
def test_create_bot_rejects_an_unsupported_proxy(proxy: str) -> None:
    with pytest.raises(ValueError, match="TELEGRAM_PROXY"):
        create_bot("123:abc", proxy=proxy)


def test_create_bot_talks_to_another_api_server() -> None:
    bot = create_bot("123:abc", api_url="http://bot-api:8081/")
    address = bot.session.api.api_url("123:abc", "getMe")
    assert address == "http://bot-api:8081/bot123:abc/getMe"


def test_create_bot_rejects_an_api_server_without_a_scheme() -> None:
    with pytest.raises(ValueError, match="TELEGRAM_API_URL"):
        create_bot("123:abc", api_url="bot-api:8081")


@pytest.mark.asyncio
async def test_start_in_a_russian_telegram_is_russian(make_dispatcher: Any) -> None:
    sent = await _dispatch(make_dispatcher, "/start", "ru")

    with use_locale("ru"):
        expected = msg_start()
    assert [message.text for message in sent] == [expected]
    assert expected != msg_start()
