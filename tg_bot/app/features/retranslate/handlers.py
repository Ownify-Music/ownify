"""Retranslate feature handlers: `/retranslate` and the language picker.

Without an explicit `lang:` argument the command does not start anything: it
shows the picker, as `[ 🌐 Translate ]` of a final card does. A tap on a
language and the command share :func:`run_retranslate`, so they always give
the same answer.
"""

import logging
import re
from dataclasses import dataclass

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from app.core.answers import alerted, explained, quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.callbacks import (
    decode_lang_force,
    decode_lang_page,
    decode_lang_pick,
    decode_translate,
)
from app.core.identity import require_user_id
from app.core.messages import (
    alert_invalid_selection,
    alert_text,
    render_backend_error,
)
from app.core.request_ids import is_request_id
from app.features.retranslate.keyboards import language_picker_for
from app.features.retranslate.messages import (
    msg_language_picker,
    msg_retranslate_started,
    msg_retranslate_usage,
)

logger = logging.getLogger(__name__)

router = Router(name="retranslate")

_LANG_TOKEN_RE = re.compile(r"lang:(\w{2,5})", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class RetranslateArgs:
    """Parsed `/retranslate` command arguments."""

    request_id: str
    force: bool = False
    target_language: str | None = None


def parse_retranslate_args(args: str) -> RetranslateArgs | None:
    """Parse `/retranslate` arguments; return `None` when the usage hint is due.

    Tokens are order-independent: `force` (literal flag, case-insensitive),
    `lang:{code}` (2-5 word characters), and the first non-flag token as the
    request id. Unknown tokens are ignored; the id must be a 32-char hex string.
    """
    force = False
    target_language: str | None = None
    request_id: str | None = None
    for token in args.split():
        if token.lower() == "force":
            force = True
            continue
        lang_match = _LANG_TOKEN_RE.fullmatch(token)
        if lang_match:
            target_language = lang_match.group(1)
            continue
        if request_id is None:
            request_id = token
            continue
        logger.debug("ignoring unknown /retranslate token: %r", token)
    if request_id is None or not is_request_id(request_id):
        return None
    return RetranslateArgs(
        request_id=request_id,
        force=force,
        target_language=target_language,
    )


async def run_retranslate(
    backend_client: BackendClient,
    request_id: str,
    *,
    telegram_user_id: int,
    force: bool = False,
    target_language: str | None = None,
) -> str:
    """Trigger a re-translation run and return the text to show the user.

    Shared by the `/retranslate` command and the language-picker callbacks:
    it never raises — backend failures are mapped to templates, so a caller
    only has to deliver the returned string.
    """
    try:
        data = await backend_client.retranslate_request(
            request_id=request_id,
            telegram_user_id=telegram_user_id,
            force=force,
            target_language=target_language,
        )
    except BackendError as exc:
        return render_backend_error(exc)
    return msg_retranslate_started(
        request_id=request_id,
        reprocessed=int(data.get("reprocessed_tracks") or 0),
        skipped=int(data.get("skipped_tracks") or 0),
        edited=int(data.get("edited_tracks") or 0),
    )


@router.message(Command("retranslate"))
async def cmd_retranslate(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
) -> None:
    """Handle `/retranslate` — pick a language, or re-run with an explicit one."""
    async with explained(message):
        user_id = require_user_id(message)
        parsed = parse_retranslate_args(command.args or "")
        if parsed is None:
            await message.answer(msg_retranslate_usage())
            return
        if parsed.target_language is None and not parsed.force:
            await message.answer(
                msg_language_picker(),
                reply_markup=await language_picker_for(
                    backend_client, user_id, parsed.request_id
                ),
            )
            return
        await message.answer(
            await run_retranslate(
                backend_client,
                parsed.request_id,
                telegram_user_id=user_id,
                force=parsed.force,
                target_language=parsed.target_language,
            )
        )


async def _replace_picker(callback: CallbackQuery, text: str) -> None:
    """Show the result where the picker was: edit the message, else alert."""
    if isinstance(callback.message, Message):
        await callback.answer()
        await quietly(callback.message.edit_text, text, reply_markup=None)
        return
    await callback.answer(alert_text(text), show_alert=True)


async def _turn_picker(
    callback: CallbackQuery, backend_client: BackendClient, request_id: str, page: int
) -> None:
    """Show another page of the languages in the picker message."""
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    markup = await language_picker_for(
        backend_client, callback.from_user.id, request_id, page
    )
    await quietly(callback.message.edit_reply_markup, reply_markup=markup)


@router.callback_query(F.data.startswith(("lang:", "langf:")))
async def on_language_pick(
    callback: CallbackQuery, backend_client: BackendClient
) -> None:
    """Handle a tap on the translation-language picker.

    A language button re-translates selectively with that language as the
    one-off override; the force toggle re-translates everything with the
    deployment's global settings. The picker message is edited in place, so
    no extra chat messages are produced.
    """
    data = callback.data or ""
    turned = decode_lang_page(data)
    if turned is not None:
        await _turn_picker(callback, backend_client, *turned)
        return
    picked = decode_lang_pick(data)
    request_id = picked[0] if picked is not None else decode_lang_force(data)
    if request_id is None:
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    async with alerted(callback):
        text = await run_retranslate(
            backend_client,
            request_id,
            telegram_user_id=callback.from_user.id,
            force=picked is None,
            target_language=picked[1] if picked is not None else None,
        )
        await _replace_picker(callback, text)


@router.callback_query(F.data.startswith("tr:"))
async def on_translate_button(
    callback: CallbackQuery, backend_client: BackendClient
) -> None:
    """`[ 🌐 Translate ]` on a final card: open the language picker.

    The picker is sent as a new message under the card, so the summary stays;
    a language tap runs the selective retranslate of that request (a playlist
    parent re-runs its children), which picks up the untranslated tracks.
    """
    request_id = decode_translate(callback.data or "")
    if request_id is None:
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.answer(
            msg_language_picker(),
            reply_markup=await language_picker_for(
                backend_client, callback.from_user.id, request_id
            ),
        )
