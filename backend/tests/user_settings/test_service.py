"""Effective per-user settings: master switch → user value → .env default."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.db.models  # noqa: F401
from app.api.user_schemas import SettingsPatch
from app.config import Settings
from app.db.base import Base
from app.extensions.registry import UserSettingsContribution
from app.user_settings.service import (
    InvalidSettingError,
    SettingLockedError,
    UserSettingsService,
)


@pytest.fixture
async def factory(tmp_path: Any) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'settings.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def _settings(**overrides: Any) -> Settings:
    base: dict[str, Any] = {
        "lyrics_translation_enabled": True,
        "lyrics_target_language": "RU",
        "lyrics_mode": "translated",
        "lyrics_cjk_romanize": False,
    }
    return Settings(**{**base, **overrides})


@pytest.mark.asyncio
async def test_a_new_user_gets_the_server_defaults(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    effective = await UserSettingsService(factory, _settings()).effective(42)

    assert effective.values == {
        "translation": "auto",
        "target_language": "ru",
        "lyrics_mode": "translated",
        "cjk_romanize": False,
        "theme": "system",
        "interface_language": "en",
        "weekly_album": True,
        "notify_lyrics": True,
        "notify_scans": True,
        "quiet_hours": "off",
    }
    assert effective.defaults == effective.values
    assert effective.customized == ()
    assert effective.locked == {}


@pytest.mark.asyncio
async def test_user_values_override_the_defaults_and_null_restores_them(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    service = UserSettingsService(factory, _settings())

    changed = await service.update(
        42,
        {"translation": "manual", "target_language": "jp", "theme": "dark"},
    )
    assert changed.values["translation"] == "manual"
    assert changed.values["target_language"] == "ja"
    assert changed.values["theme"] == "dark"
    assert changed.customized == ("translation", "target_language", "theme")

    restored = await service.update(42, {"target_language": None})
    assert restored.values["target_language"] == "ru"
    assert restored.customized == ("translation", "theme")
    # Another user is untouched.
    assert (await service.effective(7)).customized == ()


@pytest.mark.asyncio
async def test_a_changed_default_reaches_users_who_never_chose(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    await UserSettingsService(factory, _settings()).update(42, {"theme": "light"})

    effective = await UserSettingsService(
        factory, _settings(lyrics_target_language="de")
    ).effective(42)

    assert effective.values["target_language"] == "de"
    assert effective.values["theme"] == "light"


@pytest.mark.asyncio
async def test_the_master_switch_locks_translation(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    await UserSettingsService(factory, _settings()).update(42, {"translation": "auto"})
    service = UserSettingsService(factory, _settings(lyrics_translation_enabled=False))

    effective = await service.effective(42)
    assert effective.values["translation"] == "off"
    assert effective.locked == {"translation": "translation_disabled"}

    with pytest.raises(SettingLockedError) as raised:
        await service.update(42, {"translation": "manual"})
    assert raised.value.code == "translation_disabled"
    # Other settings stay changeable.
    assert (await service.update(42, {"cjk_romanize": True})).values["cjk_romanize"]


@pytest.mark.asyncio
async def test_unknown_key_is_refused(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    with pytest.raises(InvalidSettingError):
        await UserSettingsService(factory, _settings()).update(42, {"volume": 11})


class _Volume(BaseModel):
    volume: int | None = Field(default=None, ge=0, le=10)


def _with_volume(factory: async_sessionmaker[AsyncSession]) -> UserSettingsService:
    contribution = UserSettingsContribution("demo", _Volume, lambda: {"volume": 5})
    return UserSettingsService(factory, _settings(), [contribution])


@pytest.mark.asyncio
async def test_an_extension_setting_has_its_default_and_is_stored(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    service = _with_volume(factory)

    fresh = await service.effective(42)
    changed = await service.update(42, {"volume": 7, "theme": "dark"})
    reread = await service.effective(42)
    restored = await service.update(42, {"volume": None})

    assert fresh.values["volume"] == 5
    assert fresh.defaults["volume"] == 5
    assert changed.values["volume"] == 7
    assert set(changed.customized) == {"volume", "theme"}
    assert reread.values == changed.values
    assert restored.values["volume"] == 5
    assert restored.customized == ("theme",)


@pytest.mark.asyncio
async def test_an_extension_setting_is_validated_by_its_model(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    with pytest.raises(InvalidSettingError, match="volume"):
        await _with_volume(factory).update(42, {"volume": 11})


@pytest.mark.asyncio
async def test_lyrics_follow_the_interface_language_without_a_server_default(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    service = UserSettingsService(factory, _settings(lyrics_target_language=""))
    assert (await service.effective(42)).values["target_language"] == "en"

    await service.report_language(42, "ru")
    followed = await service.effective(42)
    assert followed.values["target_language"] == "ru"
    assert followed.values["interface_language"] == "ru"
    assert followed.customized == ()

    chosen = await service.update(42, {"interface_language": "en"})
    assert chosen.values["interface_language"] == "en"
    assert chosen.defaults["interface_language"] == "ru"
    assert chosen.values["target_language"] == "en"
    assert chosen.customized == ("interface_language",)


@pytest.mark.asyncio
async def test_a_server_default_for_lyrics_wins_over_the_interface(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    service = UserSettingsService(factory, _settings(lyrics_target_language="de"))
    await service.report_language(42, "ru")

    assert (await service.effective(42)).values["target_language"] == "de"


@pytest.mark.asyncio
async def test_the_old_theme_value_reads_as_system(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    service = UserSettingsService(factory, _settings())
    await service.update(42, {"theme": "telegram"})

    effective = await service.effective(42)

    assert effective.values["theme"] == "system"
    assert effective.customized == ()


@pytest.mark.asyncio
async def test_recent_languages_are_newest_first_and_at_most_five(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    service = UserSettingsService(factory, _settings())
    await service.update(42, {"target_language": "de"})
    for language in ("fr", "Spanish", "jp", "de", "it", "pl"):
        await service.remember_language(42, language)
    await service.remember_language(42, "klingon")
    await service.update(42, {"target_language": None})

    effective = await service.effective(42)

    assert effective.recent_languages == ("pl", "it", "de", "ja", "es")
    assert effective.values["target_language"] == "ru"


@pytest.mark.asyncio
async def test_the_album_of_the_week_can_be_off_for_one_or_for_everybody(
    factory: async_sessionmaker[AsyncSession],
) -> None:
    service = UserSettingsService(factory, _settings())
    assert not (await service.update(42, {"weekly_album": False})).values[
        "weekly_album"
    ]
    assert (await service.effective(43)).values["weekly_album"]

    service = UserSettingsService(factory, _settings(weekly_album_day="none"))
    effective = await service.effective(43)
    assert not effective.values["weekly_album"]
    assert effective.locked == {"weekly_album": "weekly_album_disabled"}


@pytest.mark.parametrize("hours", ["23-23", "24-08", "23:00", "8-9", ""])
def test_quiet_hours_are_two_different_hours(hours: str) -> None:
    assert SettingsPatch(telegram_user_id=1, quiet_hours="23-08").quiet_hours == "23-08"
    assert SettingsPatch(telegram_user_id=1, quiet_hours="off").quiet_hours == "off"
    with pytest.raises(ValidationError):
        SettingsPatch(telegram_user_id=1, quiet_hours=hours)
