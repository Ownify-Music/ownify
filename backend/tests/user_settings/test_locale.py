"""The interface language of a user: matching, order of resolution, reports."""

from __future__ import annotations

from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.db.models  # noqa: F401
from app.config import Settings
from app.db.base import Base
from app.user_settings.locale import match_locale, resolve_locale
from app.user_settings.service import UserSettingsService

_ALL = ("en", "ru", "pt-BR", "zh-Hans")


@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        ("ru", "ru"),
        ("RU_ru", "ru"),
        ("en-GB", "en"),
        ("pt", "pt-BR"),
        ("pt-PT", "pt-BR"),
        ("zh_TW", "zh-Hans"),
        ("zh-hans", "zh-Hans"),
        ("de", None),
        ("rus", None),
        ("", None),
        (None, None),
    ],
)
def test_match_locale(tag: str | None, expected: str | None) -> None:
    assert match_locale(tag, _ALL) == expected


@pytest.mark.parametrize(
    ("chosen", "reported", "default", "expected"),
    [
        ("en", "ru", "ru", "en"),
        (None, "ru-RU", "en", "ru"),
        (None, "sv", "ru", "ru"),
        (None, None, "en", "en"),
        ("xx", "ru", "en", "ru"),
    ],
)
def test_order_of_resolution(
    chosen: str | None, reported: str | None, default: str, expected: str
) -> None:
    row = SimpleNamespace(interface_language=chosen, telegram_language=reported)

    assert resolve_locale(row, Settings(interface_default_language=default)) == expected


def test_an_unknown_default_refuses_the_start() -> None:
    with pytest.raises(ValueError, match="INTERFACE_DEFAULT_LANGUAGE='klingon'"):
        UserSettingsService(None, Settings(interface_default_language="klingon"))  # type: ignore[arg-type]


@pytest.fixture
async def engine(tmp_path: Any) -> AsyncIterator[Any]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'locale.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.mark.asyncio
async def test_a_reported_language_is_written_once(engine: Any) -> None:
    writes: list[str] = []

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def _record(_conn: Any, _cursor: Any, statement: str, *_rest: Any) -> None:
        if not statement.lstrip().upper().startswith("SELECT"):
            writes.append(statement)

    service = UserSettingsService(
        async_sessionmaker(engine, expire_on_commit=False), Settings()
    )

    assert await service.report_language(42, "ru") == "ru"
    assert len(writes) == 1
    assert await service.report_language(42, "ru") == "ru"
    # nothing reported: the last known language stays
    assert await service.report_language(42, None) == "ru"
    assert len(writes) == 1
    assert await service.report_language(42, "en-US") == "en"
    assert len(writes) == 2


@pytest.mark.asyncio
async def test_the_users_choice_wins_over_telegram(engine: Any) -> None:
    service = UserSettingsService(
        async_sessionmaker(engine, expire_on_commit=False), Settings()
    )
    await service.update(42, {"interface_language": "ru", "theme": "dark"})

    assert await service.report_language(42, "en") == "ru"
    assert await service.locale_of(42) == "ru"
    assert (await service.effective(42)).values["theme"] == "dark"
    assert await service.locale_of(7) == "en"


@pytest.mark.asyncio
async def test_a_failing_database_gives_a_language_anyway() -> None:
    def broken() -> Any:
        raise RuntimeError("no database")

    service = UserSettingsService(
        broken,  # type: ignore[arg-type]
        Settings(interface_default_language="en"),
    )

    assert await service.locale_of(42) == "en"
    assert await service.report_language(42, "ru") == "ru"
    await service.remember_language(42, "de")
