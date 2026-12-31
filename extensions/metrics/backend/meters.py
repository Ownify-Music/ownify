"""What is counted: events of the journal, and the state at the moment asked.

Labels come from short lists: a request, a track or a person is never one.
Hosts are the exception, since links of users name any of them; after
:data:`MOST_HOSTS` the rest is ``other``.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping
from typing import Any

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    ProcessCollector,
    generate_latest,
)
from sqlalchemy import Engine, event, func, select

from app.checks.board import CheckState
from app.config import get_settings
from app.db.models import Request
from app.db.statuses import TERMINAL_STATES
from app.lyrics.lyrics_sites import LYRICS_SITES

logger = logging.getLogger(__name__)

MOST_HOSTS = 40
OTHER = "other"

_QUERY_SECONDS = (0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1, 5)
_CALL_SECONDS = (0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30)
_MODEL_SECONDS = (0.5, 1, 2, 5, 10, 20, 40, 80, 160)
_RUN_SECONDS = (1, 5, 15, 30, 60, 120, 300, 600, 1800)


class Meters:
    """Keeps the numbers of one process; they start at zero with it."""

    def __init__(self, state: Any) -> None:
        """``state`` is the application's, with every service on it."""
        self._state = state
        self.registry = CollectorRegistry()
        ProcessCollector(registry=self.registry)
        self._hosts: set[str] = set()

        self._statuses = self._counter(
            "request_statuses", "Requests that reached a status", "status"
        )
        self._runs = self._histogram(
            "lyrics_run_seconds", "How long the lyrics of a request took", _RUN_SECONDS
        )
        self._run_tracks = self._counter("lyrics_tracks", "Tracks of those runs")
        self._searches = self._counter(
            "lyrics_searches", "Answers of the lyrics providers", "provider", "result"
        )
        self._model_calls = self._counter(
            "llm_calls", "Calls to the language model", "model", "result"
        )
        self._model_seconds = self._histogram(
            "llm_call_seconds", "How long the model took", _MODEL_SECONDS
        )
        self._tokens = self._counter(
            "llm_tokens", "Tokens of the answered calls", "model", "kind"
        )
        self._cost = self._counter("llm_cost_usd", "What they cost", "model")
        self._calls = self._counter(
            "http_calls", "Calls to other services", "service", "result"
        )
        self._call_seconds = self._histogram(
            "http_call_seconds", "How long they took", _CALL_SECONDS, "service"
        )
        self._files = self._counter("files_written", "Files written", "what")
        self._providers = self._counter(
            "provider_results",
            "What the music sources gave",
            "provider",
            "result",
            "quality",
        )
        self.queries = self._histogram(
            "db_query_seconds", "How long the database took", _QUERY_SECONDS
        )
        self._requests = self._gauge("requests", "Requests by their status", "status")
        self._tasks = self._gauge("tasks_active", "Background work under way")
        self._checks = self._gauge(
            "check_ok", "1 while what is watched works, else 0", "check"
        )
        self._spent = self._gauge("llm_spent_today_usd", "Spent on the model today")
        self._budget = self._gauge("llm_budget_usd", "The budget of a day, 0 = none")
        self._free = self._gauge("disk_free_bytes", "Free space beside the library")

        self._start_at_zero()

        self._readers: dict[str, Callable[[Mapping[str, Any]], None]] = {
            "status": self._on_status,
            "lyrics_run": self._on_run,
            "lyrics_search": self._on_search,
            "llm_call": self._on_model_call,
            "http_call": self._on_http_call,
            "file_written": self._on_file,
            "provider_result": self._on_provider,
        }

    def _start_at_zero(self) -> None:
        """Name what can be named beforehand.

        A counter that appears with its first event has no zero before it, and
        Prometheus sees no growth: the first event would be missing.
        """
        for status in TERMINAL_STATES:
            self._statuses.labels(status)
        for site in LYRICS_SITES:
            for result in ("found", "nothing", "failed"):
                self._searches.labels(site.name, result)
        model = get_settings().llm_model
        for result in ("ok", "error"):
            self._model_calls.labels(model, result)
        for kind in ("prompt", "completion"):
            self._tokens.labels(model, kind)
        self._cost.labels(model)

    def read(self, name: str, fields: Mapping[str, Any]) -> None:
        """One event of the journal."""
        reader = self._readers.get(name)
        if reader is not None:
            reader(fields)

    async def text(self) -> bytes:
        """Everything, with the state of this moment."""
        for look in (self._look_at_requests, self._look_at_services):
            try:
                await look()
            except Exception:  # noqa: BLE001 - the other numbers still count
                logger.warning("a part of the metrics is not known", exc_info=True)
        return generate_latest(self.registry)

    # ─── Events ───────────────────────────────────────────────────────────────

    def _on_status(self, fields: Mapping[str, Any]) -> None:
        self._statuses.labels(fields["status"]).inc()

    def _on_run(self, fields: Mapping[str, Any]) -> None:
        self._runs.observe(fields["duration_ms"] / 1000)
        self._run_tracks.inc(fields["tracks"])

    def _on_search(self, fields: Mapping[str, Any]) -> None:
        self._searches.labels(fields["provider"], fields["result"]).inc()

    def _on_model_call(self, fields: Mapping[str, Any]) -> None:
        model = fields.get("model", "")
        self._model_calls.labels(model, "error" if "error" in fields else "ok").inc()
        if "duration_ms" in fields:
            self._model_seconds.observe(fields["duration_ms"] / 1000)
        for kind in ("prompt", "completion"):
            if f"{kind}_tokens" in fields:
                self._tokens.labels(model, kind).inc(fields[f"{kind}_tokens"])
        if "cost_usd" in fields:
            self._cost.labels(model).inc(fields["cost_usd"])

    def _on_http_call(self, fields: Mapping[str, Any]) -> None:
        service = self._host(fields["service"])
        status = fields.get("status")
        result = f"{status // 100}xx" if status else "error"
        self._calls.labels(service, result).inc()
        self._call_seconds.labels(service).observe(fields["duration_ms"] / 1000)

    def _on_file(self, fields: Mapping[str, Any]) -> None:
        self._files.labels(fields["what"]).inc()

    def _on_provider(self, fields: Mapping[str, Any]) -> None:
        self._providers.labels(
            fields["provider"], fields["result"], fields.get("quality", "")
        ).inc()

    def _host(self, name: str) -> str:
        if name not in self._hosts:
            if len(self._hosts) >= MOST_HOSTS:
                return OTHER
            self._hosts.add(name)
        return name

    # ─── The state ────────────────────────────────────────────────────────────

    async def _look_at_requests(self) -> None:
        async with self._state.session_factory() as session:
            rows = await session.execute(
                select(Request.status, func.count()).group_by(Request.status)
            )
            counts = {status: count for status, count in rows}
        # a status nobody is in any more is left out, not kept at its last value
        self._requests.clear()
        for status, count in counts.items():
            self._requests.labels(status).set(count)

    async def _look_at_services(self) -> None:
        state = self._state
        self._tasks.set(state.task_manager.active)
        self._spent.set(state.ledger.spent_today)
        self._budget.set(state.ledger.budget)
        disk = state.storage.disk()
        if disk is not None:
            self._free.set(disk.free)
        self._checks.clear()
        for key, result in state.check_board.known.items():
            if result.watched and result.answer.state is not CheckState.OFF:
                works = result.answer.state is not CheckState.FAILED
                self._checks.labels(key).set(int(works))

    # ─── Building them ────────────────────────────────────────────────────────

    def _counter(self, name: str, text: str, *labels: str) -> Counter:
        return Counter(f"ownify_{name}", text, labels, registry=self.registry)

    def _gauge(self, name: str, text: str, *labels: str) -> Gauge:
        return Gauge(f"ownify_{name}", text, labels, registry=self.registry)

    def _histogram(
        self, name: str, text: str, buckets: tuple[float, ...], *labels: str
    ) -> Histogram:
        return Histogram(
            f"ownify_{name}", text, labels, buckets=buckets, registry=self.registry
        )


def time_queries(engine: Engine, seconds: Histogram) -> Callable[[], None]:
    """Measure every statement; the answer stops it."""

    def before(_c: Any, _cursor: Any, _s: Any, _p: Any, context: Any, _m: Any) -> None:
        if context is not None:
            context.ownify_started = time.perf_counter()

    def after(_c: Any, _cursor: Any, _s: Any, _p: Any, context: Any, _m: Any) -> None:
        started = getattr(context, "ownify_started", None)
        if started is not None:
            seconds.observe(time.perf_counter() - started)

    event.listen(engine, "before_cursor_execute", before)
    event.listen(engine, "after_cursor_execute", after)

    def stop() -> None:
        event.remove(engine, "before_cursor_execute", before)
        event.remove(engine, "after_cursor_execute", after)

    return stop
