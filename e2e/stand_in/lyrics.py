"""The lyrics sites, asked by the ``syncedlyrics`` of ``packages/``."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter
from stand_in.state import answer
from stand_in.words import PLAIN, SYNCED

router = APIRouter()


@router.get("")
async def search(
    term: str, provider: str, plain: bool = False
) -> dict[str, str | None]:
    """Synced lyrics of any song but those the driver calls unknown."""
    await asyncio.sleep(answer("lyrics_delay", 0))
    if any(name in term for name in answer("songs_without_lyrics", [])):
        return {"text": None}
    return {"text": PLAIN if plain else SYNCED}
