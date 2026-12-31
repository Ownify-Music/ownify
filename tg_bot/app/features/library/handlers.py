"""Library feature handlers: `/scan` and `/stats`.

The backend scans the library in the background; its summary arrives later
as the ``library_scan_completed`` notification.
"""

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.core.answers import explained
from app.core.backend_client import BackendClient
from app.core.identity import require_user_id
from app.features.library.messages import msg_scan_started, msg_stats

logger = logging.getLogger(__name__)

router = Router(name="library")


@router.message(Command("scan"))
async def on_scan(message: Message, backend_client: BackendClient) -> None:
    """Handle `/scan` — ask the backend to register new library folders."""
    async with explained(message):
        await backend_client.start_library_scan(require_user_id(message))
        await message.answer(msg_scan_started())


@router.message(Command("stats"))
async def on_stats(message: Message, backend_client: BackendClient) -> None:
    """Handle `/stats` — the library in numbers."""
    async with explained(message):
        await message.answer(msg_stats(await backend_client.get_library_stats()))
