"""`/devices`: where a person is signed in outside Telegram.

A code for a new device opens the person's account, so everything here
happens in a private chat only, and :class:`ShownCodes` takes the code out of
the chat again.
"""

from datetime import UTC, datetime
from typing import Any

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command
from aiogram.types import CallbackQuery, LinkPreviewOptions, Message

from app.config import Settings
from app.core.answers import alerted, explained, quietly
from app.core.backend_client import BackendClient, BackendError
from app.core.identity import require_user_id
from app.core.messages import alert_invalid_selection
from app.core.shown_codes import ShownCodes
from app.core.texts import t
from app.features.devices.messages import (
    PREFIX,
    devices_keyboard,
    end_keyboard,
    list_keyboard,
    msg_code,
    msg_devices,
    msg_end_question,
)

router = Router(name="devices")


@router.message(Command("devices"), F.chat.type == ChatType.PRIVATE)
async def on_devices(message: Message, backend_client: BackendClient) -> None:
    """The list, with a button that signs each of them out."""
    async with explained(message):
        devices = await backend_client.get_devices(require_user_id(message))
        await message.answer(
            msg_devices(devices), reply_markup=devices_keyboard(devices)
        )


@router.message(Command("devices"))
async def on_devices_in_group(message: Message) -> None:
    await message.answer(t("devices-private"))


@router.callback_query(
    F.data.startswith(PREFIX), F.message.chat.type == ChatType.PRIVATE
)
async def on_button(
    callback: CallbackQuery,
    backend_client: BackendClient,
    settings: Settings,
    shown_codes: ShownCodes,
) -> None:
    """The buttons of the list, of a question and of a sign-in message."""
    step, _, device_id = (callback.data or "").removeprefix(PREFIX).partition(":")
    message, user_id = callback.message, callback.from_user.id
    if not isinstance(message, Message):
        await callback.answer(alert_invalid_selection(), show_alert=True)
        return
    async with alerted(callback):
        if step == "add":
            code = await backend_client.create_device_code(user_id)
            sent = await message.answer(
                msg_code(code["code"], settings.mini_app_url),
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
            shown_codes.show(user_id, sent, _seconds_until(code["expires_at"]))
        else:
            await _change(step, device_id, message, user_id, backend_client)
        await callback.answer()


async def _change(
    step: str,
    device_id: str,
    message: Message,
    user_id: int,
    backend_client: BackendClient,
) -> None:
    devices = await backend_client.get_devices(user_id)
    device = next((one for one in devices if one["id"] == device_id), None)
    if step in ("end", "notme") and device is not None:
        await _end(device, user_id, backend_client)
        devices.remove(device)
    if step == "notme":
        name = device["name"] if device else ""
        text = t("device-ended", name=name) if name else t("problem-device_not_found")
        await quietly(message.edit_text, f"🔐 {text}", reply_markup=list_keyboard())
    elif step == "ask" and device is not None:
        await quietly(
            message.edit_text,
            msg_end_question(device["name"]),
            reply_markup=end_keyboard(device_id),
        )
    else:
        await quietly(
            message.edit_text,
            msg_devices(devices),
            reply_markup=devices_keyboard(devices),
        )


async def _end(
    device: dict[str, Any], user_id: int, backend_client: BackendClient
) -> None:
    try:
        await backend_client.end_device(device["id"], user_id)
    except BackendError as error:
        # gone meanwhile: what was wanted
        if error.status_code != 404:
            raise


def _seconds_until(moment: str) -> float:
    left = datetime.fromisoformat(moment) - datetime.now(UTC)
    return max(left.total_seconds(), 0.0)
