"""`/devices`: the list, signing out, codes that leave the chat again."""

import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import CallbackQuery, Message
from tests.refusals import refused

from app.core.shown_codes import ShownCodes
from app.features.devices.handlers import (
    on_button,
    on_devices,
    on_devices_in_group,
    router,
)

FIREFOX = {
    "id": "d1",
    "name": "Firefox on Linux",
    "last_seen_at": "2026-12-30T10:00:00.000000+00:00",
}
PHONE = {**FIREFOX, "id": "d2", "name": "Phone"}


def _backend(**methods: Any) -> Any:
    found = {
        "get_devices": AsyncMock(return_value=[dict(FIREFOX), dict(PHONE)]),
        "end_device": AsyncMock(),
        **methods,
    }
    return MagicMock(**found)


async def _tap(data: str, backend: Any, codes: ShownCodes | None = None) -> Any:
    callback = MagicMock(spec=CallbackQuery)
    callback.data = data
    callback.from_user = SimpleNamespace(id=9)
    callback.answer = AsyncMock()
    callback.message = MagicMock(spec=Message)
    callback.message.answer = AsyncMock(return_value=MagicMock(edit_text=AsyncMock()))
    callback.message.edit_text = AsyncMock()
    settings: Any = SimpleNamespace(mini_app_url="https://m.example:9443/app")
    await on_button(callback, backend, settings, codes or ShownCodes())
    return callback


def _shown(callback: Any) -> str:
    return callback.message.edit_text.await_args.args[0]


def _data(call: Any) -> list[str]:
    rows = call.kwargs["reply_markup"].inline_keyboard
    return [button.callback_data for row in rows for button in row]


async def test_the_list() -> None:
    message: Any = SimpleNamespace(answer=AsyncMock(), from_user=SimpleNamespace(id=9))
    await on_devices(message, _backend())
    text = message.answer.await_args.args[0]
    assert "Firefox on Linux" in text and "Dec 30, 2026" in text
    assert _data(message.answer.await_args) == ["dev:ask:d1", "dev:ask:d2", "dev:add"]


async def test_only_in_a_private_chat() -> None:
    message: Any = SimpleNamespace(answer=AsyncMock())
    await on_devices_in_group(message)
    assert "private chat" in message.answer.await_args.args[0]

    # the buttons as well: a code must not come into a group
    [handler] = router.callback_query.handlers
    for kind, passes in (("private", True), ("group", False)):
        chat = SimpleNamespace(type=kind)
        tap: Any = SimpleNamespace(data="dev:add", message=SimpleNamespace(chat=chat))
        passed, _ = await handler.check(tap)
        assert bool(passed) is passes


async def test_signing_out_is_asked_first() -> None:
    backend = _backend()
    callback = await _tap("dev:ask:d1", backend)
    assert "Firefox on Linux" in _shown(callback)
    assert _data(callback.message.edit_text.await_args) == ["dev:end:d1", "dev:list"]
    backend.end_device.assert_not_awaited()

    callback = await _tap("dev:end:d1", backend)
    backend.end_device.assert_awaited_once_with("d1", 9)
    assert "Firefox" not in _shown(callback) and "Phone" in _shown(callback)


async def test_that_was_not_me() -> None:
    backend = _backend()
    callback = await _tap("dev:notme:d2", backend)
    backend.end_device.assert_awaited_once_with("d2", 9)
    assert "Phone" in _shown(callback)
    assert _data(callback.message.edit_text.await_args) == ["dev:list"]

    # signed out before, or in the same moment
    callback = await _tap("dev:notme:d9", backend)
    assert "signed out already" in _shown(callback)
    gone = AsyncMock(side_effect=refused(404, "device_not_found"))
    callback = await _tap("dev:end:d1", _backend(end_device=gone))
    assert "Firefox" not in _shown(callback)


async def test_a_refusal_is_an_alert() -> None:
    down = AsyncMock(side_effect=refused(500, "unexpected"))
    callback = await _tap("dev:end:d1", _backend(end_device=down))
    callback.message.edit_text.assert_not_awaited()
    assert callback.answer.await_args.kwargs["show_alert"] is True


@pytest.mark.parametrize("ending", ["used", "expired", "replaced"])
async def test_a_code_leaves_the_chat(ending: str) -> None:
    left = timedelta(seconds=0.05 if ending == "expired" else 600)
    code = {"code": "ABCD-EFGH", "expires_at": (datetime.now(UTC) + left).isoformat()}
    backend = _backend(create_device_code=AsyncMock(return_value=code))
    codes = ShownCodes()
    callback = await _tap("dev:add", backend, codes)
    text = callback.message.answer.await_args.args[0]
    assert "<code>ABCD-EFGH</code>" in text and "https://m.example:9443\n" in text

    sent = callback.message.answer.return_value
    sent.edit_text.assert_not_awaited()
    if ending == "used":
        codes.used(9)
    elif ending == "replaced":
        await _tap("dev:add", backend, codes)
    await asyncio.sleep(0.1)
    sent.edit_text.assert_awaited_once()
    assert "ABCD" not in sent.edit_text.await_args.args[0]
    codes.used(9)


def test_a_sign_in_of_somebody_unknown_changes_nothing() -> None:
    ShownCodes().used(1)
