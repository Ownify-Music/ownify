"""Artists feature handlers: `/artist <name>` and the buttons that open a card.

The backend answers with what it knows and says ``pending`` while it is still
reading: the card is sent at once and edited until everything is there.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, LinkPreviewOptions, Message

from app.config import Settings
from app.core.answers import quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.callbacks import decode_artist
from app.core.identity import require_user_id
from app.core.messages import (
    alert_invalid_selection,
    msg_unexpected_error,
    render_backend_error,
)
from app.extensions import BotRegistry
from app.features.artists.keyboards import build_artist_keyboard
from app.features.artists.messages import (
    msg_artist,
    msg_artist_usage,
    msg_looking_up,
)

logger = logging.getLogger(__name__)

router = Router(name="artists")

#: How often and for how long an unfinished answer is asked for again.
POLL_SECONDS = 2.0
POLL_ATTEMPTS = 12
_NO_PREVIEW = LinkPreviewOptions(is_disabled=True)


@router.message(Command("artist"))
async def on_artist(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
    settings: Settings,
    extensions: BotRegistry,
) -> None:
    """Handle `/artist <name>`."""
    name = (command.args or "").strip()
    if not name:
        await message.answer(msg_artist_usage())
        return
    card = _Card(message, backend_client, settings, extensions)
    await card.show(require_user_id(message), name=name)


@router.callback_query(F.data.startswith("art:"))
async def on_artist_button(
    callback: CallbackQuery,
    backend_client: BackendClient,
    settings: Settings,
    extensions: BotRegistry,
) -> None:
    """The artist of a request or a similar artist, as a new message."""
    asked = decode_artist(callback.data or "")
    if asked is None or not isinstance(callback.message, Message):
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    await callback.answer()
    card = _Card(callback.message, backend_client, settings, extensions)
    await card.show(callback.from_user.id, **asked)


class _Card:
    """One artist card: sent below ``message``, then edited as it fills."""

    def __init__(
        self,
        message: Message,
        backend_client: BackendClient,
        settings: Settings,
        extensions: BotRegistry,
    ) -> None:
        self._message = message
        self._backend = backend_client
        self._url = settings.mini_app_url
        self._extensions = extensions
        self._card: Message | None = None
        self._shown = ""
        self._useful = False
        self._user_id = 0

    async def show(self, user_id: int, **asked: str) -> None:
        """Send the card and keep it up to date until the answer is complete."""
        self._user_id = user_id
        try:
            for _ in range(POLL_ATTEMPTS):
                profile = await self._backend.get_artist(user_id, **asked)
                if profile.get("state") != "pending":
                    break
                await self._put(profile, unfinished=True)
                await asyncio.sleep(POLL_SECONDS)
            await self._put(profile)
        except BackendError as error:
            await self._fail(render_backend_error(error))
        except Exception:
            logger.exception("unhandled error in an artist card")
            await self._fail(msg_unexpected_error())

    async def _fail(self, text: str) -> None:
        """Say what went wrong, unless the card already tells something."""
        if not self._useful:
            await self._put_text(text)

    async def _put(self, profile: dict[str, Any], unfinished: bool = False) -> None:
        empty = not profile.get("genres") and not profile.get("biography")
        if unfinished and empty:
            await self._put_text(msg_looking_up())
            return
        rows = [
            row
            for builder in self._extensions.artist_buttons
            for row in await builder(profile, self._user_id, self._backend)
        ]
        keyboard = build_artist_keyboard(profile, self._url, rows)
        await self._put_text(msg_artist(profile), keyboard)
        self._useful = True

    async def _put_text(self, text: str, keyboard: Any = None) -> None:
        """Send or edit the card, unless it already says exactly this."""
        state = f"{text}\n{keyboard}"
        if state == self._shown:
            return
        self._shown = state
        options: dict[str, Any] = {
            "reply_markup": keyboard,
            "link_preview_options": _NO_PREVIEW,
        }
        if self._card is None:
            self._card = await self._message.answer(text, **options)
            return
        await quietly(self._card.edit_text, text, **options)
