"""The language of an update: reported to the backend, cached, guessed locally."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from aiogram.types import Chat, Message, Update, User

from app.core.backend_client import BackendError
from app.core.middlewares.locale import (
    CACHE_SECONDS,
    LocaleCache,
    LocaleMiddleware,
)
from app.core.texts import current_locale, known_locale, match_locale


class _Clock:
    now = 1000.0

    def __call__(self) -> float:
        return self.now


class _Backend:
    def __init__(self, locale: str = "ru", error: Exception | None = None) -> None:
        self.locale = locale
        self.error = error
        self.reports: list[tuple[int, str | None]] = []

    async def report_language(
        self, user_id: int, language_code: str | None, **_who: str | None
    ) -> str:
        self.reports.append((user_id, language_code))
        if self.error is not None:
            raise self.error
        return self.locale


def _update(language_code: str | None = "ru", user_id: int = 7) -> Update:
    return Update(
        update_id=1,
        message=Message(
            message_id=1,
            date=datetime.now(UTC),
            chat=Chat(id=user_id, type="private"),
            from_user=User(
                id=user_id,
                is_bot=False,
                first_name="Owner",
                language_code=language_code,
            ),
            text="/start",
        ),
    )


async def _locale_in_handler(
    middleware: LocaleMiddleware, event: Update, backend: Any
) -> str:
    async def handler(_event: Any, _data: dict[str, Any]) -> str:
        return current_locale()

    return await middleware(handler, event, {"backend_client": backend})


async def test_the_backends_answer_is_used_and_cached() -> None:
    clock, backend = _Clock(), _Backend("ru")
    middleware = LocaleMiddleware(LocaleCache(clock))

    # the user chose Russian in an English Telegram
    assert await _locale_in_handler(middleware, _update("en"), backend) == "ru"
    assert await _locale_in_handler(middleware, _update("en"), backend) == "ru"
    assert backend.reports == [(7, "en")]
    assert current_locale() == "en"

    await _locale_in_handler(middleware, _update("de"), backend)
    clock.now += CACHE_SECONDS
    await _locale_in_handler(middleware, _update("de"), backend)
    await _locale_in_handler(middleware, _update("de", user_id=8), backend)
    assert backend.reports[1:] == [(7, "de"), (7, "de"), (8, "de")]


async def test_without_the_backend_telegrams_language_is_used_and_not_cached() -> None:
    backend = _Backend(error=BackendError(None, "down"))
    middleware = LocaleMiddleware(LocaleCache())

    assert await _locale_in_handler(middleware, _update("ru-RU"), backend) == "ru"
    assert await _locale_in_handler(middleware, _update("sv"), backend) == "en"
    assert await _locale_in_handler(middleware, _update(None), backend) == "en"
    assert await _locale_in_handler(middleware, _update("ru"), None) == "ru"
    assert len(backend.reports) == 3


async def test_a_locale_without_a_catalog_is_english() -> None:
    middleware = LocaleMiddleware(LocaleCache())

    assert await _locale_in_handler(middleware, _update(), _Backend("tlh")) == "en"


def test_the_cache_takes_over_newer_answers_of_known_users() -> None:
    cache = LocaleCache(_Clock())
    cache.store(7, "en", "en")

    cache.refresh(7, "ru")
    cache.refresh(8, "ru")
    assert cache.get(7, "en") == "ru"
    assert cache.get(8, "en") is None

    cache.refresh_from(7, {"values": {"interface_language": "en"}})
    cache.refresh_from(7, {"values": {}})
    assert cache.get(7, "en") == "en"


@pytest.mark.parametrize(
    ("tag", "expected"),
    [("ru", "ru"), ("RU_ru", "ru"), ("en-GB", "en"), ("xx", None), (None, None)],
)
def test_match_locale(tag: str | None, expected: str | None) -> None:
    assert match_locale(tag) == expected


def test_known_locale() -> None:
    assert [known_locale(name) for name in ("ru", "xx", "", None)] == [
        "ru",
        "en",
        "en",
        "en",
    ]
