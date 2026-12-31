"""Who gets into the file manager."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.api.deps import verify_tma_user
from app.api.v1.router import router as v1_router
from app.config import get_settings
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.inbox.file_manager import SESSION_SECONDS, TICKET_SECONDS, FileManagerAccess

ADMIN = 7


class _World:
    def __init__(self) -> None:
        self.now = 1000.0
        self.admins = {ADMIN}
        self.access = FileManagerAccess(
            "token", lambda user: user in self.admins, lambda: self.now
        )


def test_a_ticket_works_once_and_not_for_long() -> None:
    world = _World()
    ticket = world.access.issue(ADMIN)
    cookie = world.access.redeem(ticket)
    assert world.access.user_of(cookie) == ADMIN
    assert world.access.redeem(ticket) is None
    late = world.access.issue(ADMIN)
    world.now += TICKET_SECONDS
    assert world.access.redeem(late) is None
    assert world.access.redeem("made up") is None


def test_a_session_ends() -> None:
    world = _World()
    cookie = world.access.redeem(world.access.issue(ADMIN))
    world.now += SESSION_SECONDS - 1
    assert world.access.user_of(cookie) == ADMIN
    world.now += 1
    assert world.access.user_of(cookie) is None


def test_nobody_who_is_no_administrator_any_more() -> None:
    world = _World()
    cookie, ticket = (
        world.access.redeem(world.access.issue(ADMIN)),
        world.access.issue(7),
    )
    world.admins.clear()
    assert world.access.user_of(cookie) is None
    assert world.access.redeem(ticket) is None


def test_made_up_cookies() -> None:
    world = _World()
    cookie = world.access.redeem(world.access.issue(ADMIN)) or ""
    _, until, signature = cookie.split(".")
    other = FileManagerAccess("another", lambda _: True, lambda: world.now)
    for wrong in (
        None, "", ".", "..", "7", f"8.{until}.{signature}", f"7.9999999999.{signature}",
        f"7.{until}.", f"7.{until}.é", f"x.y.{signature}",
        other.redeem(other.issue(ADMIN)),
    ):  # fmt: skip
        assert world.access.user_of(wrong) is None


@pytest.fixture
async def api(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Any]:
    monkeypatch.setenv("COMPOSE_PROFILES", "ngrok, files")
    monkeypatch.setenv("TELEGRAM_ADMIN_USER_IDS", str(ADMIN))
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", f"{ADMIN},8")
    get_settings.cache_clear()
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(v1_router)
    app.state.file_manager_access = _World().access
    user = {"id": ADMIN}
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=user["id"], first_name="T"
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="https://t/api/v1"
    ) as client:
        client.user = user  # type: ignore[attr-defined]
        yield client
    get_settings.cache_clear()


async def test_from_the_mini_app_to_the_files(api: Any) -> None:
    path = (await api.post("/tma/files/ticket")).json()["path"]
    assert (await api.get("/files/session")).status_code == 401
    opened = await api.get(path.replace("/files-open/", "/files/open/"))
    assert (opened.status_code, opened.headers["location"]) == (303, "/files/")
    cookie = opened.headers["set-cookie"]
    for part in ("HttpOnly", "Secure", "SameSite=lax", "Path=/files"):
        assert part in cookie
    value = {"Cookie": cookie.split(";")[0]}
    session = await api.get("/files/session", headers=value)
    assert (session.status_code, session.headers["x-files-user"]) == (204, str(ADMIN))
    again = await api.get(path.replace("/files-open/", "/files/open/"))
    assert again.headers["location"] == "/library/import"
    assert "set-cookie" not in again.headers


async def test_only_administrators_and_only_when_it_runs(
    api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    api.user["id"] = 8
    assert (await api.post("/tma/files/ticket")).json()["code"] == "admin_only"
    api.user["id"] = ADMIN
    monkeypatch.setenv("COMPOSE_PROFILES", "ngrok")
    get_settings.cache_clear()
    assert (await api.post("/tma/files/ticket")).status_code == 503
