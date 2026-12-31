"""What Telegram itself shows of the bot: command menu, descriptions, menu button.

These texts are registered with the Bot API once per interface language.
:class:`TelegramProfile` does it in the background after the bot starts:
it reads what Telegram has and writes only what differs, one call at a time,
because the limits for these calls are low. A flood wait is slept through;
any other failure is logged and the rest continues, so the bot works with an
older menu or without one.

The button that opens the Mini App belongs to a chat: every allowed user has
it in their own language, and :meth:`TelegramProfile.language_changed` sets it
again.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterable, Mapping
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import BotCommand, MenuButtonDefault, MenuButtonWebApp, WebAppInfo

from app.core.backend_client import BackendClient, BackendError
from app.core.texts import SOURCE_LOCALE, catalogs, known_locale, plain, use_locale

logger = logging.getLogger(__name__)

# the command menu: command → id of its description
COMMANDS = {
    "start": "start-command",
    "help": "help-command",
    "library": "library-command",
    "artist": "artist-command",
    "status": "status-command",
    "history": "history-command",
    "queue": "queue-command",
    "scan": "scan-command",
    "stats": "stats-command",
    "coverage": "coverage-command",
    "cost": "cost-command",
    "doctor": "doctor-command",
    "retranslate": "retranslate-command",
    "lyrics": "lyrics-command",
    "retrylyrics": "retrylyrics-command",
    "devices": "devices-command",
    "settings": "settings-command",
}


def telegram_languages() -> dict[str, str | None]:
    """Locale → the language code Telegram takes for it.

    Telegram knows only two-letter codes here (``pt-BR`` → ``pt``). English
    has none: a text without a code is shown for every other language.
    """
    codes: dict[str, str | None] = {SOURCE_LOCALE: None}
    for locale in catalogs().locales:
        code = locale.split("-")[0]
        if locale not in codes and code not in codes.values():
            codes[locale] = code
    return codes


class TelegramProfile:
    """Keeps the bot's texts inside Telegram in line with the catalogs."""

    def __init__(
        self,
        bot: Bot,
        backend_client: BackendClient,
        *,
        commands: Mapping[str, str],
        user_ids: Iterable[int],
        mini_app_url: str = "",
    ) -> None:
        self._bot = bot
        self._backend_client = backend_client
        self._commands = {**COMMANDS, **commands}
        self._user_ids = tuple(user_ids)
        self._url = mini_app_url.strip()
        self._locales: dict[int, str] = {}
        self._one_at_a_time = asyncio.Lock()
        self._tasks: set[asyncio.Task[None]] = set()

    def start(self) -> None:
        """Publish everything in the background."""
        self._spawn(self.publish())

    async def aclose(self) -> None:
        """Drop what is still running; the next start continues with it."""
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def language_changed(self, user_id: int, locale: str) -> None:
        """Show this user the menu button in ``locale``."""
        self._locales[user_id] = known_locale(locale)
        self._spawn(self._publish_button(user_id))

    async def publish(self) -> None:
        """Write every text that differs from what Telegram has."""
        await self._report_name()
        await self._publish_button(None)
        for user_id in self._user_ids:
            await self._learn_locale(user_id)
            if user_id in self._locales:
                await self._publish_button(user_id)
        for locale, code in telegram_languages().items():
            await self._publish_texts(locale, code)
        logger.info("command menu, descriptions and menu buttons are checked")

    def _spawn(self, work: Any) -> None:
        task = asyncio.create_task(work)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _report_name(self) -> None:
        """Tell the backend the bot's name: the Mini App makes links with it."""
        try:
            await self._backend_client.report_bot((await self._bot.me()).username or "")
        except Exception as error:  # noqa: BLE001 - the last known name stays
            logger.warning("the bot's name is not reported: %s", error)

    # ─── Texts ────────────────────────────────────────────────────────────

    async def _publish_texts(self, locale: str, code: str | None) -> None:
        with use_locale(locale):
            commands = [
                BotCommand(command=command, description=plain(message_id))
                for command, message_id in self._commands.items()
            ]
            description = plain("bot-description")
            short_description = plain("bot-short-description")
        bot, language = self._bot, {"language_code": code}
        await self._sync(
            f"command menu [{locale}]",
            _command_keys(commands),
            lambda: bot.get_my_commands(**language),
            lambda: bot.set_my_commands(commands, **language),
            _command_keys,
        )
        await self._sync(
            f"description [{locale}]",
            description,
            lambda: bot.get_my_description(**language),
            lambda: bot.set_my_description(description, **language),
            lambda answer: answer.description,
        )
        await self._sync(
            f"short description [{locale}]",
            short_description,
            lambda: bot.get_my_short_description(**language),
            lambda: bot.set_my_short_description(short_description, **language),
            lambda answer: answer.short_description,
        )

    # ─── Menu button ──────────────────────────────────────────────────────

    async def _learn_locale(self, user_id: int) -> None:
        """Ask the backend for a user's language unless it is known already.

        Without an answer the button waits for the user's next message.
        """
        if user_id in self._locales:
            return
        try:
            settings = await self._backend_client.get_settings(user_id)
        except BackendError as error:
            logger.warning(
                "language of user %s unknown: %s",
                user_id,
                error.detail or "the backend does not answer",
            )
            return
        values = settings.get("values") or {}
        # the user may have written meanwhile: that answer is newer
        self._locales.setdefault(
            user_id, known_locale(values.get("interface_language"))
        )

    async def _publish_button(self, user_id: int | None) -> None:
        """The menu button of a user's chat; ``None``: of every other chat."""
        wanted: MenuButtonWebApp | MenuButtonDefault = MenuButtonDefault()
        if self._url:
            with use_locale(self._locales.get(user_id or 0, SOURCE_LOCALE)):
                text = plain("library-menu-button")
            wanted = MenuButtonWebApp(text=text, web_app=WebAppInfo(url=self._url))
        await self._sync(
            "menu button" if user_id is None else f"menu button of user {user_id}",
            _button_key(wanted),
            lambda: self._bot.get_chat_menu_button(chat_id=user_id),
            lambda: self._bot.set_chat_menu_button(chat_id=user_id, menu_button=wanted),
            _button_key,
        )

    # ─── Calls ────────────────────────────────────────────────────────────

    async def _sync(
        self,
        name: str,
        wanted: Any,
        read: Callable[[], Awaitable[Any]],
        write: Callable[[], Awaitable[Any]],
        value_of: Callable[[Any], Any],
    ) -> None:
        """Write ``wanted`` unless Telegram has it already."""
        async with self._one_at_a_time:
            try:
                if value_of(await _patiently(read)) == wanted:
                    return
                await _patiently(write)
            except Exception as error:
                logger.warning("the bot's %s is not updated: %s", name, error)
            else:
                logger.info("the bot's %s is updated", name)


def _command_keys(commands: Iterable[BotCommand]) -> list[tuple[str, str]]:
    """The commands as plain values: objects of an answer never equal own ones."""
    return [(item.command, item.description) for item in commands]


def _button_key(button: Any) -> tuple[str, str] | None:
    """What makes two menu buttons equal: label and address of a Mini App.

    ``None`` for the ordinary menu, which Telegram names in two ways.
    """
    if not isinstance(button, MenuButtonWebApp):
        return None
    return button.text, button.web_app.url.rstrip("/")


async def _patiently(call: Callable[[], Awaitable[Any]]) -> Any:
    """The answer of a Bot API call, after the waits Telegram asks for."""
    while True:
        try:
            return await call()
        except TelegramRetryAfter as error:
            logger.info("Telegram asks to wait %s s", error.retry_after)
            await asyncio.sleep(error.retry_after)
