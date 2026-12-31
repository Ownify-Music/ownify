"""What the language model costs, what works, what the lyrics cover."""

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.core.answers import explained
from app.core.backend_client import BackendClient
from app.core.identity import require_user_id
from app.features.monitoring.messages import msg_checks, msg_cost, msg_coverage

logger = logging.getLogger(__name__)

router = Router(name="monitoring")


@router.message(Command("cost"))
async def on_cost(message: Message, backend_client: BackendClient) -> None:
    """Handle `/cost` — one's own use, for administrators everybody's too."""
    async with explained(message):
        usage = await backend_client.get_usage(require_user_id(message))
        await message.answer(msg_cost(usage))


@router.message(Command("doctor"))
async def on_doctor(message: Message, backend_client: BackendClient) -> None:
    """Handle `/doctor` — try everything now; for administrators."""
    async with explained(message):
        checks = await backend_client.run_checks(require_user_id(message))
        await message.answer(msg_checks(checks))


@router.message(Command("coverage"))
async def on_coverage(message: Message, backend_client: BackendClient) -> None:
    """Handle `/coverage` — the lyrics of the library in numbers."""
    async with explained(message):
        await message.answer(msg_coverage(await backend_client.get_lyrics_coverage()))
