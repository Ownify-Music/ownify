"""What extensions contribute to the bot, collected before the bot starts.

Each method records one contribution of the extension being registered
(:meth:`BotRegistry.begin` names it), so every error says which extension
caused it. The dispatcher, the help texts and the command menu read the
collected attributes; the registry itself never runs anything. Texts are
registered as ids of messages in the extension's catalogs, because they are
rendered in the language of the reader.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from typing import Any

from aiogram import Router
from aiogram.types import InlineKeyboardButton

from app.core.backend_client import BackendClient
from app.core.settings_kit import MessageSwitch, ServerSection, SettingsSection
from app.internal_api.kinds import NotificationKind

# ``builder(request)``: lines (HTML) of a request detail or notification payload
CardLines = Callable[[Mapping[str, Any]], Iterable[str]]
# ``await builder(profile, telegram_user_id, backend_client)``: rows of buttons
# under an artist card
ArtistButtons = Callable[
    [Mapping[str, Any], int, BackendClient],
    Awaitable[Iterable[Sequence[InlineKeyboardButton]]],
]


class ExtensionError(RuntimeError):
    """An extension could not be loaded or contributed something invalid."""


class BotRegistry:
    """Contributions of every loaded extension, in loading order."""

    def __init__(self) -> None:
        self.names: list[str] = []
        self.routers: list[Router] = []
        self.status_texts: dict[str, str] = {}
        self.card_lines: list[CardLines] = []
        self.notification_handlers: dict[str, NotificationKind] = {}
        self.artist_buttons: list[ArtistButtons] = []
        self.start_lines: list[str] = []
        self.help_lines: list[str] = []
        self.commands: dict[str, str] = {}
        self.settings_sections: list[SettingsSection] = []
        self.server_sections: list[ServerSection] = []
        self.message_switches: list[MessageSwitch] = []

    def begin(self, name: str) -> None:
        """Start recording the contributions of the extension ``name``."""
        if name in self.names:
            raise ExtensionError(f"extension {name!r} is registered twice")
        self.names.append(name)

    def add_router(self, router: Router) -> None:
        """A router that runs before the core's fallback for unknown messages."""
        self.routers.append(router)

    def add_status_texts(self, texts: Mapping[str, str]) -> None:
        """Captions of request statuses the core does not know, by message id.

        The message ``<id>-emoji`` is the emoji before the caption.
        """
        for status, text in texts.items():
            if status in self.status_texts:
                raise ExtensionError(f"status text {status!r} is added twice")
            self.status_texts[status] = text

    def add_card_lines(self, builder: CardLines) -> None:
        """Extra lines of ``/status`` and of a final card.

        ``builder(request)`` gets the request detail (``/status``) or the
        payload of ``lyrics_completed`` and returns the extension's lines.
        """
        self.card_lines.append(builder)

    def add_artist_buttons(self, builder: ArtistButtons) -> None:
        """Rows of buttons under the artist card, above the similar artists.

        ``await builder(profile, telegram_user_id, backend_client)`` gets the
        backend's answer about the artist (``name``, ``mbid``,
        ``library_id``, …) and who looks at the card. It runs again each
        time the card is completed.
        """
        self.artist_buttons.append(builder)

    def add_notification_handler(self, kind: str, handler: NotificationKind) -> None:
        """Delivers a notification type the core does not know."""
        if not isinstance(handler, NotificationKind):
            raise ExtensionError(
                f"notification handler {kind!r} is not a NotificationKind"
            )
        if kind in self.notification_handlers:
            raise ExtensionError(f"notification handler {kind!r} is added twice")
        self.notification_handlers[kind] = handler

    def add_help_lines(
        self, start: Iterable[str] = (), help: Iterable[str] = ()
    ) -> None:
        """Paragraphs appended to the ``/start`` and ``/help`` answers.

        Ids of messages.
        """
        self.start_lines.extend(start)
        self.help_lines.extend(help)

    def add_commands(self, commands: Mapping[str, str]) -> None:
        """Entries of the bot's command menu: command → id of its description."""
        for command, message_id in commands.items():
            if command in self.commands:
                raise ExtensionError(f"command /{command} is added twice")
            self.commands[command] = message_id

    def add_server_section(self, section: ServerSection) -> None:
        """A sub-menu of the settings of the server, for administrators."""
        if not isinstance(section, ServerSection):
            raise ExtensionError("a server section is not a ServerSection")
        menus = {item.menu for item in self.server_sections}
        keys = {key for item in self.server_sections for key in item.keys}
        if section.menu in menus or keys & section.keys:
            raise ExtensionError(f"server menu {section.menu!r} is added twice")
        self.server_sections.append(section)

    def add_message_switch(self, switch: MessageSwitch) -> None:
        """A kind of messages in `/settings` → Messages: on or off.

        Its backend part says which types it stands for
        (``add_notification_preference``).
        """
        if any(item.key == switch.key for item in self.message_switches):
            raise ExtensionError(f"message switch {switch.key!r} is added twice")
        self.message_switches.append(switch)

    def add_settings_section(self, section: SettingsSection) -> None:
        """A sub-menu of `/settings` for the extension's user settings."""
        if not isinstance(section, SettingsSection):
            raise ExtensionError("a settings section is not a SettingsSection")
        menus = {item.menu for item in self.settings_sections}
        keys = {key for item in self.settings_sections for key in item.keys}
        if section.menu in menus:
            raise ExtensionError(f"settings menu {section.menu!r} is added twice")
        for key in section.keys:
            if key in keys:
                raise ExtensionError(f"settings key {key!r} is added twice")
        self.settings_sections.append(section)
