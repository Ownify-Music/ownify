"""Taps on what a module's container offers: actions of a card, settings.

The buttons of a card open in place: the card's own buttons stay above them,
so nothing has to be remembered to go back. What a button names is looked up
in a fresh answer of the backend.
"""

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app.core.answers import alerted, quietly
from app.core.backend_client import BackendClient
from app.core.messages import (
    alert_invalid_selection,
    alert_text,
)
from app.core.problems import problem_text
from app.core.remote_extensions import (
    OPEN,
    RESET,
    SET,
    START,
    Container,
    RemoteContainers,
    card_rows,
    decode_card,
    decode_setting_tap,
    digest,
    opened_rows,
    request_actions,
    with_rows,
)
from app.core.texts import plain
from app.features.remote.settings_menu import (
    find_change,
    find_container,
    menu_keyboard,
    menu_text,
)

logger = logging.getLogger(__name__)

router = Router(name="remote")

_GONE = "extension_unavailable"


async def _alert_gone(callback: CallbackQuery) -> None:
    await callback.answer(alert_text(problem_text(_GONE)), show_alert=True)


@router.callback_query(F.data.regexp(r"^rx:[mba][rt]:"))
async def on_card_tap(
    callback: CallbackQuery, backend_client: BackendClient, remotes: RemoteContainers
) -> None:
    """Open or close the actions of a card, or start one of them."""
    decoded = decode_card(callback.data or "")
    if decoded is None:
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    what, one_track, request_id, action = decoded

    async with alerted(callback):
        containers = await remotes.get(
            backend_client, callback.from_user.id, fresh=True
        )
        if what == START:
            await _start(callback, backend_client, containers, decoded)
            return
        rows = opened_rows if what == OPEN else card_rows
        offered = rows(containers, one_track, request_id)
        if offered or what != OPEN:
            await callback.answer()
        else:
            await _alert_gone(callback)
        await _redraw(callback, offered)


async def _start(
    callback: CallbackQuery,
    backend_client: BackendClient,
    containers: list[Container],
    tapped: tuple[str, bool, str, str],
) -> None:
    _what, one_track, request_id, token = tapped
    for container, action in request_actions(containers, one_track):
        if digest(container["name"], action["id"]) != token:
            continue
        job = await backend_client.start_remote_action(
            callback.from_user.id,
            container["name"],
            action["id"],
            {"kind": "request", "id": request_id},
        )
        # a job that ended at once has already said so in a message
        running = job.get("state") == "running"
        await callback.answer(plain("remote-started-alert") if running else None)
        return
    await _alert_gone(callback)
    await _redraw(callback, card_rows(containers, one_track, request_id))


async def _redraw(callback: CallbackQuery, rows: list) -> None:
    card = callback.message
    if not isinstance(card, Message):
        return
    markup = with_rows(card.reply_markup, rows)
    await quietly(card.edit_reply_markup, reply_markup=markup)


@router.callback_query(F.data.regexp(r"^rx:[csd]:"))
async def on_settings_tap(
    callback: CallbackQuery, backend_client: BackendClient, remotes: RemoteContainers
) -> None:
    """Show a container's settings, change one, or bring the defaults back."""
    decoded = decode_setting_tap(callback.data or "")
    if decoded is None:
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    what, token, value = decoded
    user_id = callback.from_user.id

    async with alerted(callback):
        containers = await remotes.get(backend_client, user_id, fresh=True)
        change = None
        if what == SET:
            change = find_change(containers, token, value)
            container = change[0] if change else None
        else:
            container = find_container(containers, token)
            if container is not None and what == RESET:
                keys = (field["key"] for field in container["settings"])
                change = (container, dict.fromkeys(keys))
        if container is None:
            await _alert_gone(callback)
            return
        if change is not None:
            container = await backend_client.update_remote_settings(
                user_id, container["name"], change[1]
            )
            remotes.forget(user_id)
        await callback.answer(
            plain("settings-saved-alert") if change is not None else None
        )
        if isinstance(callback.message, Message):
            await quietly(
                callback.message.edit_text,
                menu_text(container),
                reply_markup=menu_keyboard(container),
            )
