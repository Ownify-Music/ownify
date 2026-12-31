"""Who the Mini App routes let in."""

from __future__ import annotations

import json
import time
from typing import Any
from urllib.parse import urlencode

import httpx
import pytest
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)
from tests.api.tma_world import (
    ALLOWED_ID,
    BOT_TOKEN,
    USER,
    Env,
    StubNavidrome,
    build_app,
    init_data,
)

from app.config import get_settings
from app.db.base import Base
from app.extensions import ExtensionRegistry

MOCK_HASH = "89d6079ad6762351f38c6dbbc41bb53048019256a9443988af7a48bcad16ba31"


@pytest.mark.asyncio
async def test_me_returns_user_and_library(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/me", headers={"X-Telegram-Init-Data": init_data()}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["user"] == {
        "id": ALLOWED_ID,
        "first_name": "sil",
        "last_name": None,
        "username": "sil",
        "photo_url": None,
        "is_premium": False,
    }
    assert body["library"] == {"artists": 2, "albums": 11, "tracks": 1847}
    assert body["dev_mode"] is False
    assert body["version"] == env.app.version


@pytest.mark.asyncio
async def test_me_answers_in_the_language_of_the_init_data(
    env: Env, tmp_path: Any
) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'me.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    env.app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    locales = []
    for code in ("ru", None, 5, "sv"):
        headers = {"X-Telegram-Init-Data": init_data({**USER, "language_code": code})}
        response = await env.client.get("/api/v1/tma/me", headers=headers)
        locales.append(response.json()["locale"])
    await engine.dispose()

    # no usable code: the last reported language stays; "sv" is not offered
    assert locales == ["ru", "ru", "ru", "en"]


@pytest.mark.asyncio
async def test_extensions_lists_the_enabled_ones(env: Env) -> None:
    headers = {"X-Telegram-Init-Data": init_data()}
    none = await env.client.get("/api/v1/tma/extensions", headers=headers)
    env.app.state.extensions = ExtensionRegistry()
    env.app.state.extensions.begin("karaoke")
    env.app.state.extensions.add_client_operations(
        [("get", "/api/v1/tma/songs/{song_id}")]
    )
    one = await env.client.get("/api/v1/tma/extensions", headers=headers)

    assert none.json() == {"enabled": [], "operations": []}
    assert one.json() == {
        "enabled": ["karaoke"],
        "operations": ["GET /tma/songs/{song_id}"],
    }
    assert (await env.client.get("/api/v1/tma/extensions")).status_code == 401


@pytest.mark.asyncio
async def test_me_without_header_returns_401(env: Env) -> None:
    response = await env.client.get("/api/v1/tma/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Not signed in"}


@pytest.mark.asyncio
async def test_me_with_tampered_init_data_returns_401(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/me",
        headers={"X-Telegram-Init-Data": init_data(hash_override="0" * 64)},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid Telegram initData: invalid_signature"}


@pytest.mark.asyncio
async def test_me_with_stale_init_data_returns_401(env: Env) -> None:
    stale = init_data(auth_date=int(time.time()) - 100_000)
    response = await env.client.get(
        "/api/v1/tma/me", headers={"X-Telegram-Init-Data": stale}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid Telegram initData: expired"}


@pytest.mark.asyncio
async def test_me_non_allowlisted_user_returns_403(env: Env) -> None:
    stranger = {"id": 999, "first_name": "stranger"}
    response = await env.client.get(
        "/api/v1/tma/me", headers={"X-Telegram-Init-Data": init_data(user=stranger)}
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "User not allowed"}


@pytest.mark.asyncio
async def test_me_navidrome_down_degrades_to_null_library(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", str(ALLOWED_ID))
    monkeypatch.setenv("TMA_DEV_MODE", "false")
    get_settings.cache_clear()

    app = build_app(StubNavidrome(fail=True), dev_mode=False)
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    try:
        response = await client.get(
            "/api/v1/tma/me", headers={"X-Telegram-Init-Data": init_data()}
        )
    finally:
        await client.aclose()
        get_settings.cache_clear()

    assert response.status_code == 200
    assert response.json()["library"] is None


@pytest.mark.asyncio
async def test_dev_mode_accepts_mock_hash(dev_env: Env) -> None:
    mock_user = {"id": ALLOWED_ID, "first_name": "Dev", "username": "dev"}
    fields = {"auth_date": str(int(time.time())), "user": json.dumps(mock_user)}
    init_data = urlencode({**fields, "hash": MOCK_HASH})

    response = await dev_env.client.get(
        "/api/v1/tma/me", headers={"X-Telegram-Init-Data": init_data}
    )

    assert response.status_code == 200
    assert response.json()["user"]["first_name"] == "Dev"


@pytest.mark.asyncio
async def test_dev_mode_still_rejects_bad_real_signature(dev_env: Env) -> None:
    response = await dev_env.client.get(
        "/api/v1/tma/me",
        headers={"X-Telegram-Init-Data": init_data(hash_override="f" * 64)},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid Telegram initData: invalid_signature"}


@pytest.mark.asyncio
async def test_dev_mode_disabled_rejects_mock_hash(env: Env) -> None:
    mock_user = {"id": ALLOWED_ID, "first_name": "Dev"}
    fields = {"auth_date": str(int(time.time())), "user": json.dumps(mock_user)}
    init_data = urlencode({**fields, "hash": MOCK_HASH})

    response = await env.client.get(
        "/api/v1/tma/me", headers={"X-Telegram-Init-Data": init_data}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid Telegram initData: invalid_signature"}


def _mock_init_data(encoded_hash: str | None = None) -> str:
    """Mock initData with the SDK hash, optionally percent-encoded by hand."""
    mock_user = {"id": ALLOWED_ID, "first_name": "Dev"}
    fields = {"auth_date": str(int(time.time())), "user": json.dumps(mock_user)}
    if encoded_hash is None:
        return urlencode({**fields, "hash": MOCK_HASH})
    return urlencode(fields) + "&hash=" + encoded_hash


@pytest.mark.parametrize(
    "proxy_headers",
    [
        {"X-Ownify-Gateway": "1"},
        {"X-Forwarded-For": "203.0.113.7"},
        {"X-Ownify-Gateway": "1", "X-Forwarded-For": "203.0.113.7"},
    ],
)
@pytest.mark.asyncio
async def test_dev_mode_rejects_mock_hash_through_the_gateway(
    dev_env: Env, proxy_headers: dict[str, str]
) -> None:
    response = await dev_env.client.get(
        "/api/v1/tma/me",
        headers={"X-Telegram-Init-Data": _mock_init_data(), **proxy_headers},
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Dev mode mock initData is not allowed through the gateway"
    }


@pytest.mark.asyncio
async def test_dev_mode_percent_encoded_mock_hash_is_still_rejected_via_gateway(
    dev_env: Env,
) -> None:
    """The old nginx regex missed a percent-encoded hash; the marker does not."""
    encoded = "".join(f"%{ord(ch):02x}" for ch in MOCK_HASH[:4]) + MOCK_HASH[4:]

    response = await dev_env.client.get(
        "/api/v1/tma/me",
        headers={
            "X-Telegram-Init-Data": _mock_init_data(encoded),
            "X-Ownify-Gateway": "1",
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_dev_mode_with_ngrok_free_custom_domain_is_still_rejected(
    dev_env: Env,
) -> None:
    """No "ngrok" anywhere — the old substring check let this through."""
    response = await dev_env.client.get(
        "/api/v1/tma/me",
        headers={
            "X-Telegram-Init-Data": _mock_init_data(),
            "X-Forwarded-For": "198.51.100.1",
            "Origin": "https://music.example.com",
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_non_ascii_hash_is_rejected_with_401_not_500(env: Env) -> None:
    mock_user = {"id": ALLOWED_ID, "first_name": "X"}
    fields = {"auth_date": str(int(time.time())), "user": json.dumps(mock_user)}
    init_data = urlencode(fields) + "&hash=%C3%A9" + "a" * 62

    response = await env.client.get(
        "/api/v1/tma/me", headers={"X-Telegram-Init-Data": init_data}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid Telegram initData: invalid_signature"}
