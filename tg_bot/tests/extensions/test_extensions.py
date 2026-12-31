"""Tests of the bot's extension loader, registry and their use by the dispatcher."""

from __future__ import annotations

import importlib
import sys
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from aiogram import Bot, Router
from aiogram.client.session.base import BaseSession
from aiogram.filters import Command
from aiogram.methods import SendMessage, TelegramMethod
from aiogram.types import Chat, Message, Update, User

from app.config import Settings
from app.core.factory import create_dispatcher
from app.core.messages import msg_help, msg_start
from app.extensions import BotRegistry, ExtensionError, load_extensions
from app.internal_api.kinds import NotificationKind
from app.internal_api.messages import notification_kinds

USER_ID = 7

HELLO = """
from aiogram import Router

router = Router(name="%s")


def register(registry):
    registry.add_router(router)
"""


@pytest.fixture
def make_package(tmp_path: Path) -> Iterator[Callable[[dict[str, str]], ModuleType]]:
    """Build a throw-away package whose sub-packages are extensions."""
    names: list[str] = []

    def _make(extensions: dict[str, str]) -> ModuleType:
        name = f"botext_{uuid.uuid4().hex}"
        root = tmp_path / name
        root.mkdir()
        (root / "__init__.py").write_text("", encoding="utf-8")
        (root / "helpers.py").write_text("X = 1\n", encoding="utf-8")
        for ext, source in extensions.items():
            (root / ext).mkdir()
            (root / ext / "__init__.py").write_text(source, encoding="utf-8")
        names.append(name)
        importlib.invalidate_caches()
        return importlib.import_module(name)

    sys.path.insert(0, str(tmp_path))
    yield _make
    sys.path.remove(str(tmp_path))
    for module in [m for m in sys.modules if m.split(".")[0] in names]:
        del sys.modules[module]


def test_every_sub_package_registers_in_name_order(make_package) -> None:
    package = make_package({"zeta": HELLO % "zeta", "alpha": HELLO % "alpha"})

    registry = load_extensions(package=package)

    assert registry.names == ["alpha", "zeta"]
    assert [item.name for item in registry.routers] == ["alpha", "zeta"]


def test_broken_extensions_stop_the_start_with_their_name(make_package) -> None:
    with pytest.raises(ExtensionError, match="'quiet' has no register"):
        load_extensions(package=make_package({"quiet": "X = 1\n"}))
    with pytest.raises(ExtensionError, match="'bad' failed to register: boom"):
        load_extensions(
            package=make_package(
                {"bad": "def register(registry):\n    raise ValueError('boom')\n"}
            )
        )
    with pytest.raises(ExtensionError, match="'gone' failed to import"):
        load_extensions(package=make_package({"gone": "import nowhere_at_all\n"}))


def test_the_bot_package_loads() -> None:
    assert isinstance(load_extensions(), BotRegistry)


def test_duplicates_are_refused() -> None:
    registry = BotRegistry()
    registry.begin("demo")
    registry.add_status_texts({"searching": "demo-status-searching"})
    registry.add_notification_handler("demo_event", NotificationKind(str))
    registry.add_commands({"hello": "demo-hello-command"})

    with pytest.raises(ExtensionError, match="twice"):
        registry.begin("demo")
    with pytest.raises(ExtensionError, match="'searching' is added twice"):
        registry.add_status_texts({"searching": "again"})
    with pytest.raises(ExtensionError, match="'demo_event' is added twice"):
        registry.add_notification_handler("demo_event", NotificationKind(str))
    with pytest.raises(ExtensionError, match="not a NotificationKind"):
        registry.add_notification_handler("other_event", _noop)  # type: ignore[arg-type]
    with pytest.raises(ExtensionError, match="/hello is added twice"):
        registry.add_commands({"hello": "demo-again-command"})


async def _noop(*args: Any, **kwargs: Any) -> None:
    return None


class _RecordingSession(BaseSession):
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


def _registry_with_hello() -> BotRegistry:
    router = Router(name="hello")

    @router.message(Command("hello"))
    async def on_hello(message: Message) -> None:
        await message.answer("Hello from an extension")

    registry = BotRegistry()
    registry.begin("hello")
    registry.add_router(router)
    registry.add_help_lines(start=["retry"], help=["retry"])
    return registry


async def _send(registry: BotRegistry, text: str) -> list[str]:
    settings = Settings(_env_file=None, telegram_allowed_user_ids=[USER_ID])  # type: ignore[call-arg]
    session = _RecordingSession()
    bot = Bot(token="42:TEST", session=session)
    dispatcher = create_dispatcher(settings, registry)
    try:
        update = Update(
            update_id=1,
            message=Message(
                message_id=1,
                date=datetime.now(UTC),
                chat=Chat(id=USER_ID, type="private"),
                from_user=User(id=USER_ID, is_bot=False, first_name="Owner"),
                text=text,
            ),
        )
        await dispatcher.feed_update(bot, update, settings=settings)
    finally:
        for sub_router in dispatcher.sub_routers:
            sub_router._parent_router = None
    return [message.text for message in session.sent]


async def test_extension_routers_run_before_the_fallback() -> None:
    assert await _send(_registry_with_hello(), "/hello") == ["Hello from an extension"]


async def test_start_and_help_carry_the_extension_texts() -> None:
    # any id will do; the extension's own texts are tested with the catalogs
    registry = _registry_with_hello()

    assert await _send(registry, "/start") == [f"{msg_start()}\n\nRetry"]
    assert await _send(registry, "/help") == [f"{msg_help()}\n\nRetry"]


def test_the_dispatcher_orders_extension_routers_before_the_fallback() -> None:
    dispatcher = create_dispatcher(Settings(_env_file=None), _registry_with_hello())  # type: ignore[call-arg]
    try:
        names = [sub_router.name for sub_router in dispatcher.sub_routers]
    finally:
        for sub_router in dispatcher.sub_routers:
            sub_router._parent_router = None

    assert names[-2:] == ["hello", "fallback"]
    assert isinstance(dispatcher["extensions"], BotRegistry)


def test_module_folders_load_their_bot_part(tmp_path: Path) -> None:
    from app.extensions.folders import extensions_root, install_finder

    name = f"demo_{uuid.uuid4().hex[:8]}"
    (tmp_path / name / "tg_bot").mkdir(parents=True)
    (tmp_path / name / "tg_bot" / "__init__.py").write_text(
        HELLO % name, encoding="utf-8"
    )
    (tmp_path / "backend_only" / "backend").mkdir(parents=True)
    (tmp_path / "backend_only" / "backend" / "__init__.py").write_text("", "utf-8")
    try:
        registry = load_extensions(root=tmp_path)
    finally:
        install_finder("app.extensions", extensions_root(), "tg_bot")
        for module in [
            m for m in sys.modules if m.startswith(f"app.extensions.{name}")
        ]:
            del sys.modules[module]

    assert registry.names == [name]
    assert [item.name for item in registry.routers] == [name]


def test_only_enabled_module_folders_load(tmp_path: Path) -> None:
    from app.extensions.folders import extensions_root, install_finder

    on, off = (f"demo_{uuid.uuid4().hex[:8]}" for _ in range(2))
    for name in (on, off):
        (tmp_path / name / "tg_bot").mkdir(parents=True)
        (tmp_path / name / "tg_bot" / "__init__.py").write_text(
            HELLO % name, encoding="utf-8"
        )
    try:
        registry = load_extensions(root=tmp_path, enabled=[on, "missing"])
    finally:
        install_finder("app.extensions", extensions_root(), "tg_bot")
        for module in [m for m in sys.modules if m.startswith("app.extensions.demo_")]:
            del sys.modules[module]

    assert registry.names == [on]


def test_enabled_names_come_from_the_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.extensions.folders import enabled_names

    monkeypatch.setenv("ENABLED_EXTENSIONS", "sources,")
    assert enabled_names() == {"sources"}
    monkeypatch.setenv("ENABLED_EXTENSIONS", "")
    assert enabled_names() == set()


def test_an_extension_type_joins_the_core_types_but_never_replaces_one() -> None:
    registry = BotRegistry()
    registry.begin("demo")
    registry.add_notification_handler("demo_event", NotificationKind(str))

    assert "demo_event" in notification_kinds(registry)
    assert "lyrics_completed" in notification_kinds(registry)

    registry.add_notification_handler("request_failed", NotificationKind(str))
    with pytest.raises(ExtensionError, match="belongs to the core"):
        notification_kinds(registry)


def test_an_extension_adds_card_lines() -> None:
    from app.internal_api.messages import render_lyrics_completed

    registry = BotRegistry()
    registry.begin("demo")
    registry.add_card_lines(lambda request: [f"from {request.get('origin')}"])

    done = {"artist_name": "A", "album_name": "B", "audio_quality": "FLAC 16/44.1"}
    assert render_lyrics_completed({**done, "origin": "x"}, registry).endswith(
        "\n🎧 FLAC 16/44.1\nfrom x"
    )
    assert "from x" not in render_lyrics_completed(
        {**done, "origin": "x", "retranslate": True}, registry
    )


async def test_the_core_alone_answers_unknown_messages() -> None:
    from app.core.messages import msg_unknown_message

    assert await _send(BotRegistry(), "Radiohead OK Computer") == [
        msg_unknown_message()
    ]
