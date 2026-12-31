"""Settings of the server: over ``.env``, live, kept, and for administrators."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.access.people import People
from app.api.deps import verify_internal_token, verify_tma_user
from app.api.v1.router import router
from app.config import Settings
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.models import Base
from app.extensions import ExtensionError, ExtensionRegistry
from app.server_settings.core import CoreServerSettings
from app.server_settings.service import STATE_KEY, ServerSettings, SettingsGroup
from app.user_settings.service import InvalidSettingError, UserSettingsService

ANN, BOB = 7, 8
Factory = async_sessionmaker


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'server.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def env() -> Settings:
    return Settings(
        telegram_allowed_user_ids=f"{ANN},{BOB}",
        telegram_admin_user_ids="",
        lyrics_translation_enabled=True,
        lyrics_target_language="",
        lyrics_mode="translated",
        lyrics_cjk_romanize=False,
        interface_default_language="en",
    )


def _service(factory: Factory, env: Settings, **options: Any) -> ServerSettings:
    return ServerSettings(
        factory, [SettingsGroup(CoreServerSettings, lambda: env, **options)]
    )


async def test_a_change_is_live_kept_and_taken_back(
    factory: Factory, env: Settings
) -> None:
    service = _service(factory, env)
    await service.update({"lyrics_mode": "bilingual", "lyrics_target_language": "DE"})

    view = service.view()
    assert (env.lyrics_mode, env.lyrics_target_language) == ("bilingual", "de")
    assert view.defaults["lyrics_mode"] == "translated"
    assert set(view.customized) == {"lyrics_mode", "lyrics_target_language"}

    # another start, with what .env says
    restarted = env.model_copy(
        update={"lyrics_mode": "translated", "lyrics_target_language": ""}
    )
    service = _service(factory, restarted)
    await service.load()
    assert restarted.lyrics_mode == "bilingual"

    view = await service.update({"lyrics_mode": None})
    assert restarted.lyrics_mode == "translated"
    assert view.customized == ("lyrics_target_language",)


@pytest.mark.parametrize(
    "change",
    [
        {"lyrics_mode": "loud"},
        {"lyrics_target_language": "klingon"},
        {"interface_default_language": "sv"},
        {"telegram_bot_token": "x"},
    ],
)
async def test_a_refused_value_changes_nothing(
    factory: Factory, env: Settings, change: dict[str, Any]
) -> None:
    service = _service(factory, env)
    with pytest.raises(InvalidSettingError):
        await service.update({"lyrics_cjk_romanize": True, **change})
    assert env.lyrics_cjk_romanize is False
    assert service.view().customized == ()


async def test_what_is_stored_but_no_longer_valid_is_ignored(
    factory: Factory, env: Settings
) -> None:
    stored = {"lyrics_mode": "loud", "gone": 1, "lyrics_cjk_romanize": True}
    async with factory() as session:
        await repository.set_server_state(session, STATE_KEY, stored)
    service = _service(factory, env)
    await service.load()
    assert (env.lyrics_mode, env.lyrics_cjk_romanize) == ("translated", True)


async def test_whoever_keeps_a_copy_is_told_once(
    factory: Factory, env: Settings
) -> None:
    told: list[bool] = []

    async def changed() -> None:
        told.append(env.lyrics_translation_enabled)

    service = _service(factory, env, changed=changed)
    await service.update(
        {"lyrics_translation_enabled": False, "lyrics_cjk_romanize": True}
    )
    assert told == [False]


async def test_people_who_chose_nothing_follow(factory: Factory, env: Settings) -> None:
    people = UserSettingsService(factory, env)
    service = _service(factory, env)
    await service.update(
        {"interface_default_language": "de", "lyrics_translation_enabled": False}
    )
    effective = await people.effective(BOB)
    assert effective.values["interface_language"] == "de"
    assert effective.values["target_language"] == "de"
    assert "translation" in effective.locked


def test_a_module_adds_settings_of_its_own() -> None:
    class Order(BaseModel):
        order: str | None = None

    registry = ExtensionRegistry()
    registry.add_server_settings(Order, lambda: SimpleNamespace(order="a"))
    assert registry.server_settings[0].model is Order
    with pytest.raises(ExtensionError):
        registry.add_server_settings(Order, lambda: SimpleNamespace(order="a"))
    with pytest.raises(ExtensionError):
        registry.add_server_settings(dict, dict)  # type: ignore[arg-type]


async def test_only_administrators_see_and_change_them(
    factory: Factory, env: Settings
) -> None:
    people = People(env, factory)
    await people.load()
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.state.people = people
    app.state.server_settings = _service(factory, env)
    app.dependency_overrides[verify_internal_token] = lambda: None
    caller = TmaUser(id=ANN, first_name="A")
    app.dependency_overrides[verify_tma_user] = lambda: caller
    path, mini_app = "/api/v1/server-settings", "/api/v1/tma/server-settings"
    change = {"changes": {"lyrics_mode": "bilingual"}}
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        answer = await client.patch(mini_app, json=change)
        assert answer.json()["customized"] == ["lyrics_mode"]
        read = await client.get(path, params={"telegram_user_id": ANN})
        assert read.json() == answer.json()
        refused = await client.patch(mini_app, json={"changes": {"lyrics_mode": "x"}})
        assert (refused.status_code, refused.json()["code"]) == (422, "invalid_setting")

        caller = TmaUser(id=BOB, first_name="B")
        for denied in (
            await client.get(mini_app),
            await client.patch(mini_app, json=change),
            await client.get(path, params={"telegram_user_id": BOB}),
            await client.patch(path, json={**change, "telegram_user_id": BOB}),
        ):
            assert denied.status_code == 403
