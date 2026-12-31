"""Tests for ``GET``/``PATCH /api/v1/settings`` and ``/api/v1/tma/settings``."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, NamedTuple

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.db.models  # noqa: F401
from app.api.deps import verify_tma_user
from app.api.v1.router import router as v1_router
from app.config import get_settings
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.base import Base

TOKEN = "settings-token"
HEADERS = {"X-Internal-Token": TOKEN}
URL = "/api/v1/settings"
TMA_URL = "/api/v1/tma/settings"


class _Env(NamedTuple):
    app: FastAPI
    client: httpx.AsyncClient


@pytest.fixture
async def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> AsyncIterator[_Env]:
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", TOKEN)
    monkeypatch.setenv("LYRICS_TARGET_LANGUAGE", "ru")
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "42")
    get_settings.cache_clear()
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'api.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    app = FastAPI()
    app.include_router(v1_router)
    register_problem_handlers(app)
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=42, first_name="Tester"
    )
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield _Env(app=app, client=client)
    await client.aclose()
    await engine.dispose()
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_internal_get_returns_the_defaults(env: _Env) -> None:
    response = await env.client.get(
        URL, headers=HEADERS, params={"telegram_user_id": 42}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["values"]["translation"] == "auto"
    assert body["values"]["target_language"] == "ru"
    assert body["customized"] == []
    assert body["locked"] == {}


@pytest.mark.asyncio
async def test_internal_patch_changes_and_resets(env: _Env) -> None:
    changed = await env.client.patch(
        URL,
        headers=HEADERS,
        json={
            "telegram_user_id": 42,
            "lyrics_mode": "bilingual",
            "target_language": "Russian",
        },
    )
    assert changed.status_code == 200
    assert changed.json()["values"]["lyrics_mode"] == "bilingual"
    assert changed.json()["values"]["target_language"] == "ru"
    assert sorted(changed.json()["customized"]) == ["lyrics_mode", "target_language"]

    reset = await env.client.patch(
        URL, headers=HEADERS, json={"telegram_user_id": 42, "lyrics_mode": None}
    )
    assert reset.json()["values"]["lyrics_mode"] == "translated"
    assert reset.json()["customized"] == ["target_language"]


@pytest.mark.asyncio
async def test_tma_and_bot_see_the_same_settings(env: _Env) -> None:
    patched = await env.client.patch(TMA_URL, json={"theme": "dark"})
    assert patched.status_code == 200

    internal = await env.client.get(
        URL, headers=HEADERS, params={"telegram_user_id": 42}
    )
    tma = await env.client.get(TMA_URL)

    assert internal.json()["values"]["theme"] == "dark"
    assert tma.json() == internal.json()


@pytest.mark.parametrize(
    "body",
    [
        {"translation": "always"},
        {"target_language": "klingon"},
        {"playlist_group_ratio": 0.0},
        {"playlist_small_album_tracks": 51},
        {"theme": "pink"},
        {"theme": "telegram"},
        {"interface_language": "klingon"},
        {"volume": 11},
    ],
)
@pytest.mark.asyncio
async def test_invalid_values_are_refused(env: _Env, body: dict[str, Any]) -> None:
    response = await env.client.patch(TMA_URL, json=body)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_locked_translation_is_a_409(
    env: _Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LYRICS_TRANSLATION_ENABLED", "false")
    get_settings.cache_clear()

    response = await env.client.patch(TMA_URL, json={"translation": "manual"})
    current = await env.client.get(TMA_URL)

    assert response.status_code == 409
    assert response.json()["code"] == "translation_disabled"
    assert current.json()["values"]["translation"] == "off"
    assert current.json()["locked"] == {"translation": "translation_disabled"}


@pytest.mark.asyncio
async def test_internal_routes_require_the_token(env: _Env) -> None:
    response = await env.client.get(URL, params={"telegram_user_id": 42})

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_the_bot_reports_a_language_and_gets_the_locale(env: _Env) -> None:
    url = "/api/v1/users/42/locale"
    reported = await env.client.put(
        url, headers=HEADERS, json={"language_code": "ru-RU"}
    )
    settings = await env.client.patch(TMA_URL, json={"interface_language": "en"})
    chosen = await env.client.put(url, headers=HEADERS, json={"language_code": "ru"})
    nothing = await env.client.put(url, headers=HEADERS, json={"language_code": None})
    stranger = await env.client.put(url, json={"language_code": "ru"})

    assert (reported.status_code, reported.json()) == (200, {"locale": "ru"})
    assert settings.json()["values"]["interface_language"] == "en"
    assert settings.json()["defaults"]["interface_language"] == "ru"
    assert chosen.json() == nothing.json() == {"locale": "en"}
    assert stranger.status_code == 401


async def test_nothing_is_recorded_of_a_stranger(env: _Env) -> None:
    answer = await env.client.put(
        "/api/v1/users/99/locale",
        headers=HEADERS,
        json={"language_code": "de", "name": "Eve"},
    )
    assert answer.json() == {"locale": "de"}
    async with env.app.state.session_factory() as session:
        assert await repository.get_user_settings(session, 99) is None
        assert await repository.list_server_users(session) == []


@pytest.mark.asyncio
async def test_the_response_lists_the_recent_languages(env: _Env) -> None:
    await env.client.patch(TMA_URL, json={"target_language": "de"})
    response = await env.client.patch(TMA_URL, json={"target_language": "jp"})

    assert response.json()["recent_languages"] == ["ja", "de"]
