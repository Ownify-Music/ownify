"""Tests of the extension registry and of running its contributions."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config import Settings, get_settings
from app.core.task_manager import TaskManager
from app.extensions import ExtensionError, ExtensionRegistry
from app.extensions.runtime import (
    extension_health,
    request_statuses,
    run_before_migrations,
    start_extensions,
    stop_extensions,
    waiting_statuses,
)
from app.health import router as health_router


class _DemoSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None)
    demo_value: int = 3


def _registry(name: str = "demo") -> ExtensionRegistry:
    registry = ExtensionRegistry()
    registry.begin(name)
    return registry


def test_a_problem_code_belongs_to_one_owner() -> None:
    registry = _registry()
    registry.add_problem_codes({"too_cold": ["degrees"], "too_far": []})
    assert registry.problem_codes == {"demo": {"too_cold": ("degrees",), "too_far": ()}}

    registry.begin("other")
    for code in ("too_cold", "wrong_state"):  # the module's and the core's
        with pytest.raises(ExtensionError, match=f"{code!r} is added twice"):
            registry.add_problem_codes({code: []})


def test_a_name_registers_once() -> None:
    registry = _registry()

    with pytest.raises(ExtensionError, match="twice"):
        registry.begin("demo")


def test_single_slots_name_their_first_owner() -> None:
    registry = _registry("first")
    registry.set_track_lister(object())
    registry.begin("second")

    with pytest.raises(ExtensionError, match="track lister is already set by 'first'"):
        registry.set_track_lister(object())


def test_extension_statuses_are_inserted_before_their_core_status() -> None:
    registry = _registry()
    registry.add_statuses(["fetching", "checking"])

    order = request_statuses(registry)

    assert order[:4] == ("queued", "fetching", "checking", "importing")
    assert order[-1] == "cancelled"


def test_without_extensions_the_order_is_the_core_one() -> None:
    assert request_statuses(ExtensionRegistry())[:2] == ("queued", "importing")


def test_extension_statuses_must_be_new_and_placed_before_a_known_one() -> None:
    registry = _registry()
    registry.add_statuses(["fetching"], before="nowhere")
    with pytest.raises(ExtensionError, match="'demo': no status 'nowhere'"):
        request_statuses(registry)

    registry = _registry()
    registry.add_statuses(["imported"])
    with pytest.raises(ExtensionError, match="'imported' already exists"):
        request_statuses(registry)


def test_settings_are_one_instance_read_from_the_environment(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_VALUE", "7")
    registry = _registry()
    registry.add_settings(_DemoSettings)
    registry.add_settings(_DemoSettings)

    registry.load_settings()

    assert registry.settings_models == [_DemoSettings]
    assert registry.settings(_DemoSettings).demo_value == 7
    assert registry.settings(_DemoSettings) is registry.settings(_DemoSettings)


def test_settings_must_be_declared_and_be_settings() -> None:
    registry = _registry()

    with pytest.raises(ExtensionError, match="BaseSettings"):
        registry.add_settings(dict)  # type: ignore[arg-type]
    with pytest.raises(ExtensionError, match="not declared"):
        registry.settings(_DemoSettings)


def test_task_names_have_a_prefix_and_are_unique() -> None:
    registry = _registry()

    async def factory(state: Any) -> None:
        return None

    with pytest.raises(ExtensionError, match="prefix:name"):
        registry.add_task("plain", factory)
    registry.add_task("demo:loop", factory)
    with pytest.raises(ExtensionError, match="twice"):
        registry.add_task("demo:loop", factory)


def test_a_notification_type_has_one_preference() -> None:
    registry = _registry()
    registry.add_notification_preference("notify_demo", ["demo_done"])
    registry.add_question_notifications(["demo_question"])

    assert registry.question_notifications == {"demo_question"}
    for name in ("demo_done", "lyrics_completed"):  # the module's and the core's
        with pytest.raises(ExtensionError, match=f"{name!r} has a preference"):
            registry.add_notification_preference("notify_more", [name])


def test_contract_and_health_names_are_unique() -> None:
    registry = _registry()
    registry.add_bot_operations([("GET", "/api/v1/demo")])
    registry.add_health("thing", _ok)

    assert registry.bot_operations[0].owner == "demo"
    with pytest.raises(ExtensionError, match="GET /api/v1/demo is added twice"):
        registry.add_bot_operations([("get", "/api/v1/demo")])
    # the same route may be in both contracts
    registry.add_client_operations([("get", "/api/v1/demo")])
    assert registry.client_operations[0].owner == "demo"
    with pytest.raises(ExtensionError, match="'thing' is added twice"):
        registry.add_health("thing", _ok)


def test_contributions_are_recorded_with_their_owner(tmp_path) -> None:
    registry = _registry()
    registry.add_statuses(["checking", "waiting"], waiting=["waiting"])
    registry.add_migrations(tmp_path, branch="demo")
    registry.add_notifications(tmp_path / "notifications.json")
    registry.add_backup_exclusions(["cache"])
    registry.add_lyrics_source("source")
    registry.add_request_view(dict, {"RequestListItem": _Fields})

    assert registry.statuses[0].statuses == ("checking", "waiting")
    assert registry.statuses[0].before == "importing"
    assert waiting_statuses(registry) == ("waiting",)
    with pytest.raises(ExtensionError, match="'asking' is not one"):
        registry.add_statuses(["fetching"], waiting=["asking"])
    assert registry.migrations[0].owner == "demo"
    assert registry.notification_schemas == [tmp_path / "notifications.json"]
    assert registry.backup_exclusions == ["cache"]
    assert registry.lyrics_sources == ["source"]
    assert registry.request_views[0].owner == "demo"
    assert registry.request_views[0].schemas == {"RequestListItem": _Fields}
    with pytest.raises(ExtensionError, match="not a pydantic model"):
        registry.add_request_view(dict, {"RequestListItem": dict})  # type: ignore[dict-item]


class _Fields(BaseModel):
    note: str | None = None


async def _ok(state: Any) -> bool:
    return True


async def test_startup_runs_hooks_then_tasks_and_shutdown_reverses() -> None:
    registry = _registry()
    calls: list[str] = []
    started = asyncio.Event()

    async def first(state: Any) -> None:
        calls.append(f"start:{state}")

    async def second_stop(state: Any) -> None:
        calls.append("stop:second")

    async def first_stop(state: Any) -> None:
        calls.append("stop:first")
        raise RuntimeError("ignored")

    async def loop(state: Any) -> None:
        calls.append("task")
        started.set()

    registry.add_startup(first)
    registry.add_task("demo:loop", loop)
    registry.add_shutdown(first_stop)
    registry.add_shutdown(second_stop)
    manager = TaskManager(max_concurrency=1)

    await start_extensions(registry, "state", manager)
    await asyncio.wait_for(started.wait(), timeout=1)
    await stop_extensions(registry, "state")
    await manager.shutdown()

    assert calls == ["start:state", "task", "stop:second", "stop:first"]


async def test_before_migrations_hooks_see_the_engine_and_path() -> None:
    registry = _registry()
    seen: list[tuple[Any, str]] = []

    async def hook(engine: Any, path: str) -> None:
        seen.append((engine, path))

    registry.add_before_migrations(hook)
    await run_before_migrations(registry, "engine", "/data/db/ownify.db")

    assert seen == [("engine", "/data/db/ownify.db")]


async def test_health_reports_every_check_and_a_failure_as_false() -> None:
    registry = _registry()

    async def broken(state: Any) -> bool:
        raise RuntimeError("down")

    registry.add_health("thing", _ok)
    registry.add_health("other", broken)

    assert await extension_health(registry, None) == {"thing": True, "other": False}


async def test_the_health_endpoint_adds_extension_components() -> None:
    registry = _registry()
    registry.add_health("thing", _ok)
    app = FastAPI()
    app.include_router(health_router)
    app.state.extensions = registry
    app.state.http_client = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200))
    )
    app.dependency_overrides[get_settings] = lambda: Settings()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        body = (await client.get("/health")).json()

    assert body["thing_reachable"] is True
    assert body["status"] == "ok"
