"""``GET /metrics``: its token, the events it counts and the dashboard."""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from prometheus_client.parser import text_string_to_metric_families
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.checks.board import OFF, OK, CheckAnswer, CheckResult, failed
from app.core.journal import record
from app.core.problems import register_problem_handlers
from app.db.models import Base, Request
from app.extensions import metrics
from app.extensions.metrics.meters import MOST_HOSTS, time_queries
from app.extensions.metrics.settings import MetricsSettings
from app.extensions.registry import ExtensionRegistry

DASHBOARD = Path(__file__).parents[2] / "grafana" / "dashboards" / "ownify.json"


def _check(name: str, answer: CheckAnswer, watched: bool = True) -> CheckResult:
    return CheckResult(name, None, None, watched, answer)


class _Server:
    def __init__(self, factory: async_sessionmaker, token: str) -> None:
        registry = ExtensionRegistry()
        registry.begin("metrics")
        metrics.register(registry)
        registry._settings[MetricsSettings] = MetricsSettings(metrics_token=token)
        self.app = FastAPI()
        register_problem_handlers(self.app)
        self.app.include_router(metrics.router, prefix="/api/v1")
        self.state = self.app.state
        self.state.extensions = registry
        self.state.session_factory = factory
        self.state.task_manager = SimpleNamespace(active=2)
        self.state.ledger = SimpleNamespace(spent_today=0.25, budget=1.0)
        self.state.storage = SimpleNamespace(disk=lambda: SimpleNamespace(free=7))
        self.state.check_board = SimpleNamespace(
            known={
                "navidrome": _check("navidrome", failed("x")),
                "database": _check("database", OK),
                "translation": _check("translation", OFF),
                "disk": _check("disk", OK, watched=False),
            }
        )

    async def get(self, **headers: str) -> httpx.Response:
        transport = httpx.ASGITransport(app=self.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            return await c.get("/api/v1/metrics", headers=headers)

    async def numbers(self) -> dict[tuple[str, ...], float]:
        """By name and label values, in the order of the labels' names."""
        answer = await self.get(Authorization="Bearer secret")
        assert answer.status_code == 200
        return {
            (sample.name, *(v for _, v in sorted(sample.labels.items()))): sample.value
            for family in text_string_to_metric_families(answer.text)
            for sample in family.samples
        }


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[async_sessionmaker]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'metrics.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def server(factory) -> AsyncIterator[_Server]:
    server = _Server(factory, "secret")
    await metrics.start(server.state)
    yield server
    await metrics.stop(server.state)


async def test_only_with_the_token(server: _Server, factory) -> None:
    assert (await server.get()).status_code == 401
    assert (await server.get(Authorization="Bearer other")).status_code == 401
    assert (await server.get(Authorization="Bearer secret")).status_code == 200
    # without one nobody gets them, not even with an empty one
    closed = _Server(factory, "")
    assert (await closed.get(Authorization="Bearer ")).status_code == 401


async def test_a_first_event_has_a_zero_before_it(server: _Server) -> None:
    numbers = await server.numbers()
    assert numbers[("ownify_request_statuses_total", "failed")] == 0
    assert numbers[("ownify_lyrics_searches_total", "lrclib", "found")] == 0


async def test_the_events_are_counted(server: _Server) -> None:
    record("status", status="failed", request_id="r1")
    record("lyrics_run", tracks=12, duration_ms=20_000)
    record("lyrics_search", provider="lrclib", result="found")
    record(
        "llm_call",
        model="small",
        prompt_tokens=10,
        completion_tokens=5,
        cost_usd=0.5,
        duration_ms=1500,
    )
    record("llm_call", model="small", error="HTTP 500", duration_ms=100)
    record("http_call", service="a.example", status=204, duration_ms=60)
    record("http_call", service="a.example", error="ConnectError", duration_ms=60)
    record("file_written", what="tags", path="/x")
    record("provider_result", provider="p", result="nothing")
    record("something_else", what="new")

    numbers = await server.numbers()
    expected = {
        ("ownify_request_statuses_total", "failed"): 1,
        ("ownify_lyrics_run_seconds_sum",): 20,
        ("ownify_lyrics_tracks_total",): 12,
        ("ownify_lyrics_searches_total", "lrclib", "found"): 1,
        ("ownify_llm_calls_total", "small", "ok"): 1,
        ("ownify_llm_calls_total", "small", "error"): 1,
        ("ownify_llm_tokens_total", "prompt", "small"): 10,
        ("ownify_llm_tokens_total", "completion", "small"): 5,
        ("ownify_llm_cost_usd_total", "small"): 0.5,
        ("ownify_http_calls_total", "2xx", "a.example"): 1,
        ("ownify_http_calls_total", "error", "a.example"): 1,
        ("ownify_files_written_total", "tags"): 1,
        ("ownify_provider_results_total", "p", "", "nothing"): 1,
    }
    assert {key: numbers.get(key) for key in expected} == expected


async def test_the_state_of_the_moment(server: _Server, factory) -> None:
    async with factory() as session:
        session.add(
            Request(id="r1", telegram_user_id=1, source_type="link", status="queued")
        )
        await session.commit()
    numbers = await server.numbers()
    assert numbers[("ownify_requests", "queued")] == 1
    assert numbers[("ownify_tasks_active",)] == 2
    assert numbers[("ownify_llm_spent_today_usd",)] == 0.25
    assert numbers[("ownify_disk_free_bytes",)] == 7
    checks = {key[1]: value for key, value in numbers.items() if "check_ok" in key[0]}
    assert checks == {"navidrome": 0, "database": 1}

    async with factory() as session:
        (await session.get(Request, "r1")).status = "completed"
        await session.commit()
    # a part that is not known leaves the others
    del server.state.ledger
    numbers = await server.numbers()
    assert ("ownify_requests", "queued") not in numbers
    assert numbers[("ownify_requests", "completed")] == 1


async def test_links_of_users_do_not_grow_it_for_ever(server: _Server) -> None:
    for number in range(MOST_HOSTS + 5):
        record("http_call", service=f"{number}.example", status=200, duration_ms=1)
    numbers = await server.numbers()
    assert numbers[("ownify_http_calls_total", "2xx", "other")] == 5


async def test_the_database_is_timed_until_it_stops(server: _Server, tmp_path) -> None:
    engine = create_async_engine("sqlite+aiosqlite://")
    stop = time_queries(engine.sync_engine, server.state.meters.queries)
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    stop()
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    await engine.dispose()
    assert (await server.numbers())[("ownify_db_query_seconds_count",)] == 1


@pytest.mark.skipif(
    not DASHBOARD.exists(), reason="the image has the backend part only"
)
async def test_the_dashboard_asks_for_numbers_that_exist(server: _Server) -> None:
    known = {
        f"{metric.name}{suffix}"
        for metric in server.state.meters.registry.collect()
        for suffix in ("", "_total", "_bucket", "_count", "_sum")
    }
    panels = json.loads(DASHBOARD.read_text(encoding="utf-8"))["panels"]
    asked = {
        name
        for panel in panels
        for target in panel.get("targets", [])
        for name in re.findall(r"\b(?:ownify|process)_\w+", target["expr"])
    }
    assert len(asked) > 10
    assert asked - known == set()
