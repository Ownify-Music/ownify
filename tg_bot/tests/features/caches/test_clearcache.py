"""Tests for `/clearcache`."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import Message
from tests.contract import check_response
from tests.refusals import NOT_EDITABLE, refused

from app.features.caches.handlers import on_clearcache, on_clearcache_button
from app.features.caches.messages import keyboard, msg_choose


class FakeMessage:
    def __init__(self) -> None:
        self.from_user = SimpleNamespace(id=7)
        self.answers: list[tuple[str, Any]] = []

    async def answer(self, text: str, reply_markup: Any = None) -> None:
        self.answers.append((text, reply_markup))


class Backend:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls: list[tuple[str, int]] = []

    async def clear_cache(self, name: str, telegram_user_id: int) -> int:
        self.calls.append((name, telegram_user_id))
        if self.error:
            raise self.error
        return check_response("DELETE", "/api/v1/caches/{name}", {"removed": 5})[
            "removed"
        ]


async def _send(args: str | None, backend: Backend) -> list[tuple[str, Any]]:
    message = FakeMessage()
    await on_clearcache(message, SimpleNamespace(args=args), backend)  # type: ignore[arg-type]
    return message.answers


@pytest.mark.asyncio
async def test_the_named_cache_is_emptied() -> None:
    backend = Backend()
    assert await _send(" Lyrics ", backend) == [("🧹 5 entries removed", None)]
    assert backend.calls == [("lyrics", 7)]


@pytest.mark.asyncio
@pytest.mark.parametrize("args", [None, "everything"])
async def test_without_a_name_both_are_explained(args: str | None) -> None:
    backend = Backend()
    assert await _send(args, backend) == [(msg_choose(), keyboard())]
    assert not backend.calls


@pytest.mark.asyncio
async def test_others_are_refused() -> None:
    answers = await _send("lyrics", Backend(refused(403, "admin_only")))
    assert "Only an administrator" in answers[0][0]


@pytest.mark.asyncio
@pytest.mark.parametrize("refusal", [None, NOT_EDITABLE])
async def test_a_button_names_the_cache(refusal: Exception | None) -> None:
    message = MagicMock(spec=Message)
    message.edit_text = AsyncMock(side_effect=refusal)
    callback = SimpleNamespace(
        data="clearcache:translations",
        message=message,
        from_user=SimpleNamespace(id=7),
        answer=AsyncMock(),
    )
    backend = Backend()
    await on_clearcache_button(callback, backend)  # type: ignore[arg-type]
    assert backend.calls == [("translations", 7)]
    message.edit_text.assert_awaited_once()
    callback.answer.assert_awaited_once()
