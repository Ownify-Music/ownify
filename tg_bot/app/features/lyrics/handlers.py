"""Lyrics feature handlers: `/lyrics` and `/retrylyrics`.

The feature owns the lyrics of one track: their preview and another look for
them, with the question before corrected lyrics are replaced.
"""

import logging
import re
from dataclasses import dataclass
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from app.core.answers import alerted, explained, quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.callbacks import (
    decode_replace_lyrics,
)
from app.core.identity import require_user_id
from app.core.messages import (
    alert_invalid_selection,
)
from app.core.request_ids import is_request_id
from app.features.lyrics.keyboards import replace_lyrics_keyboard
from app.features.lyrics.messages import (
    msg_lyrics_edited,
    msg_lyrics_preview,
    msg_lyrics_usage,
    msg_retrylyrics_started,
    msg_retrylyrics_usage,
)

logger = logging.getLogger(__name__)

router = Router(name="lyrics")

MAX_TRACK_NUMBER = 9999

_TRACK_NUMBER_RE = re.compile(r"\d{1,4}")


@dataclass(frozen=True, slots=True)
class TrackLyricsArgs:
    """Parsed `/lyrics` and `/retrylyrics` command arguments."""

    request_id: str
    track_number: int


def parse_track_lyrics_args(args: str) -> TrackLyricsArgs | None:
    """Parse `{request_id} {track_number}`; `None` when the usage hint is due.

    Exactly two tokens are required: a 32-char hex request id and a 1-based
    track number within `MAX_TRACK_NUMBER`. The track number is the same
    human-facing identifier the backend keys both per-track endpoints by.
    """
    tokens = args.split()
    if len(tokens) != 2:
        return None
    request_id, raw_number = tokens
    if not is_request_id(request_id):
        return None
    if not _TRACK_NUMBER_RE.fullmatch(raw_number):
        return None
    track_number = int(raw_number)
    if track_number < 1 or track_number > MAX_TRACK_NUMBER:
        return None
    return TrackLyricsArgs(request_id=request_id, track_number=track_number)


def render_preview(preview: dict[str, Any], fallback_number: int) -> str:
    """Render a lyrics-preview payload, falling back to the requested number."""
    return msg_lyrics_preview(
        title=preview.get("title"),
        track_number=int(preview.get("track_number") or fallback_number),
        lyrics_status=preview.get("lyrics_status"),
        source_language=preview.get("source_language"),
        content=str(preview.get("content") or ""),
        content_truncated=bool(preview.get("content_truncated")),
    )


@router.message(Command("retrylyrics"))
async def cmd_retrylyrics(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
) -> None:
    """Handle `/retrylyrics` — re-run the pipeline for one track only."""
    async with explained(message):
        user_id = require_user_id(message)
        parsed = parse_track_lyrics_args(command.args or "")
        if parsed is None:
            await message.answer(msg_retrylyrics_usage())
            return
        try:
            await backend_client.retry_lyrics(
                parsed.request_id, parsed.track_number, telegram_user_id=user_id
            )
        except BackendError as exc:
            if exc.code != "lyrics_edited":
                raise
            await message.answer(
                msg_lyrics_edited(),
                reply_markup=replace_lyrics_keyboard(
                    parsed.request_id, parsed.track_number
                ),
            )
            return
        await message.answer(
            msg_retrylyrics_started(parsed.request_id, parsed.track_number)
        )


@router.callback_query(F.data.startswith("relyr:"))
async def on_replace_lyrics(
    callback: CallbackQuery, backend_client: BackendClient
) -> None:
    """The corrected lyrics may go: look for the lyrics of the track again."""
    found = decode_replace_lyrics(callback.data or "")
    if found is None or not isinstance(callback.message, Message):
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    request_id, number = found
    async with alerted(callback):
        await backend_client.retry_lyrics(
            request_id,
            number,
            telegram_user_id=callback.from_user.id,
            replace_edited=True,
        )
        # without the button: a second tap would search again
        await quietly(
            callback.message.edit_text, msg_retrylyrics_started(request_id, number)
        )
        await callback.answer()


@router.message(Command("lyrics"))
async def cmd_lyrics(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
) -> None:
    """Handle `/lyrics` — preview a track's lyrics in a single round-trip."""
    async with explained(message):
        user_id = require_user_id(message)
        parsed = parse_track_lyrics_args(command.args or "")
        if parsed is None:
            await message.answer(msg_lyrics_usage())
            return
        preview = await backend_client.get_lyrics_preview(
            parsed.request_id, parsed.track_number, telegram_user_id=user_id
        )
        await message.answer(render_preview(preview, parsed.track_number))
