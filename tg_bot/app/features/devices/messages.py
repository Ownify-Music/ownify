"""Texts and buttons of the devices."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any
from urllib.parse import urlsplit

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.core.formatting import short_date
from app.core.messages import esc, shorten
from app.core.texts import plain, t

PREFIX = "dev:"
# a button takes one line
_BUTTON_NAME = 28


def msg_devices(devices: Sequence[Mapping[str, Any]]) -> str:
    title = f"🔐 <b>{t('devices-title')}</b>"
    if not devices:
        return f"{title}\n\n{t('devices-none')}"
    lines = [title, t("devices-hint")]
    for device in devices:
        used = short_date(datetime.fromisoformat(device["last_seen_at"]))
        lines += [
            "",
            f"<b>{esc(device['name'])}</b>",
            t("device-last-used", date=used),
        ]
    return "\n".join(lines)


def devices_keyboard(devices: Sequence[Mapping[str, Any]]) -> InlineKeyboardMarkup:
    """`[ ✖ name ]` for each, and `[ Add a device ]`."""
    builder = InlineKeyboardBuilder()
    for device in devices:
        builder.button(
            text=f"✖ {shorten(device['name'], _BUTTON_NAME)}",
            callback_data=f"{PREFIX}ask:{device['id']}",
        )
    builder.button(text=plain("device-add-button"), callback_data=f"{PREFIX}add")
    return builder.adjust(1).as_markup()


def msg_end_question(name: str) -> str:
    return t("device-end-question", name=name)


def end_keyboard(device_id: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=plain("device-end-button"), callback_data=f"{PREFIX}end:{device_id}"
    )
    builder.button(text=plain("cancel-button"), callback_data=f"{PREFIX}list")
    return builder.adjust(2).as_markup()


def msg_code(code: str, mini_app_url: str) -> str:
    """The code to copy, and where to type it."""
    lines = [f"🔑 <b>{t('device-code-title')}</b>", "", f"<code>{esc(code)}</code>", ""]
    address = urlsplit(mini_app_url.strip())
    if address.netloc:
        where = f"{address.scheme}://{address.netloc}"
        lines += [t("device-address", address=where), ""]
    return "\n".join([*lines, t("device-code-hint")])


def msg_signed_in(payload: Mapping[str, Any]) -> str:
    """Render ``device_signed_in``."""
    lines = [
        f"🔐 <b>{t('device-signed-in')}</b>",
        esc(str(payload.get("name") or "")),
    ]
    if payload.get("address"):
        lines.append(t("device-address", address=str(payload["address"])))
    return "\n".join(lines)


def signed_in_keyboard(
    _request_id: str, payload: Mapping[str, Any]
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=plain("device-not-me-button"),
        callback_data=f"{PREFIX}notme:{payload['device_id']}",
    )
    return builder.as_markup()


def list_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=plain("devices-title"), callback_data=f"{PREFIX}list")
    return builder.as_markup()


def msg_guessed(payload: Mapping[str, Any]) -> str:
    """Render ``device_codes_guessed``."""
    return f"⚠️ {t('device-codes-guessed', count=int(payload.get('attempts') or 0))}"
