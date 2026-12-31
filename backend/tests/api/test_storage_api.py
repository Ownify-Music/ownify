"""Settings → Storage: who may clean up, and what is answered."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

from app.api.deps import get_storage, verify_tma_user
from app.api.v1.router import router
from app.config import get_settings
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.library.storage import CleanUpRunningError, Storage


@pytest.fixture(autouse=True)
def _owner(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "7,8")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


async def _call(
    storage: Storage, method: str, path: str, user: int = 7
) -> httpx.Response:
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(id=user, first_name="A")
    app.dependency_overrides[get_storage] = lambda: storage
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        return await client.request(method, f"/api/v1{path}")


async def test_the_disk_and_its_areas(tmp_path: Path) -> None:
    (tmp_path / "1.flac").write_bytes(b"12345")
    storage = Storage(tmp_path, tmp_path, warn_below_gb=10**9)
    body = (await _call(storage, "GET", "/tma/storage")).json()
    assert body["areas"] == [{"name": "library", "bytes": 5, "cleanable_bytes": 0}]
    assert body["total_bytes"] >= body["free_bytes"] > 0
    assert (body["low"], body["can_clean_up"]) == (True, True)
    assert body["scan_interval_hours"] == 24
    other = (await _call(storage, "GET", "/tma/storage", user=8)).json()
    assert other["can_clean_up"] is False


async def test_only_the_owner_cleans_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage = Storage(tmp_path, tmp_path)
    path = "/tma/storage/cleanup"
    answer = await _call(storage, "POST", path)
    assert (answer.status_code, answer.json()) == (200, {"freed_bytes": 0})
    answer = await _call(storage, "POST", path, user=8)
    assert (answer.status_code, answer.json()["code"]) == (403, "admin_only")

    async def busy() -> int:
        raise CleanUpRunningError

    monkeypatch.setattr(storage, "clean_up", busy)
    answer = await _call(storage, "POST", path)
    assert (answer.status_code, answer.json()["code"]) == (409, "cleanup_running")
