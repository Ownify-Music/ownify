"""Unit tests for the asyncio TaskManager."""

from __future__ import annotations

import asyncio
import logging

import pytest

from app.core.task_manager import TaskManager, is_supervisor

TM_LOGGER = "app.core.task_manager"


# ─── Concurrency bounding ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_semaphore_limits_concurrency() -> None:
    manager = TaskManager(max_concurrency=2)
    release = asyncio.Event()
    active = 0
    peak = 0

    async def worker() -> None:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await release.wait()
        active -= 1

    for i in range(4):
        await manager.spawn(f"worker-{i}", worker())

    for _ in range(200):
        if active == 2:
            break
        await asyncio.sleep(0.01)

    assert peak == 2  # semaphore admits exactly max_concurrency bodies

    release.set()
    await manager.shutdown()


@pytest.mark.asyncio
async def test_all_tasks_run_to_completion_below_limit() -> None:
    manager = TaskManager(max_concurrency=10)
    done: list[int] = []

    async def worker(idx: int) -> None:
        await asyncio.sleep(0)
        done.append(idx)

    for i in range(3):
        await manager.spawn(f"worker-{i}", worker(i))

    for _ in range(200):
        if len(done) == 3:
            break
        await asyncio.sleep(0.01)

    await manager.shutdown()

    assert sorted(done) == [0, 1, 2]
    assert all(not manager.is_running(f"worker-{i}") for i in range(3))


# ─── Duplicate names ─────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_duplicate_name_is_not_spawned(
    caplog: pytest.LogCaptureFixture,
) -> None:
    manager = TaskManager(max_concurrency=5)
    started = asyncio.Event()

    async def blocker() -> None:
        started.set()
        await asyncio.sleep(60)

    await manager.spawn("dup", blocker())
    await started.wait()

    with caplog.at_level(logging.WARNING, logger=TM_LOGGER):
        await manager.spawn("dup", blocker())

    assert any(
        "duplicate spawn ignored" in record.getMessage() for record in caplog.records
    )
    assert manager.is_running("dup")

    await manager.shutdown()


@pytest.mark.asyncio
async def test_spawn_allowed_again_after_previous_finishes() -> None:
    manager = TaskManager(max_concurrency=5)
    runs = 0

    async def quick() -> None:
        nonlocal runs
        runs += 1

    await manager.spawn("reusable", quick())
    for _ in range(200):
        if not manager.is_running("reusable"):
            break
        await asyncio.sleep(0.01)

    await manager.spawn("reusable", quick())
    for _ in range(200):
        if not manager.is_running("reusable"):
            break
        await asyncio.sleep(0.01)

    assert runs == 2
    await manager.shutdown()


# ─── Shutdown ────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_shutdown_cancels_running_tasks(
    caplog: pytest.LogCaptureFixture,
) -> None:
    manager = TaskManager(max_concurrency=5)
    started = asyncio.Event()
    cancelled = asyncio.Event()

    async def forever() -> None:
        started.set()
        try:
            await asyncio.sleep(3600)
        except asyncio.CancelledError:
            cancelled.set()
            raise

    await manager.spawn("forever", forever())
    await started.wait()

    with caplog.at_level(logging.INFO, logger=TM_LOGGER):
        await manager.shutdown()

    assert cancelled.is_set()
    assert any(
        "TaskManager shutdown complete" in record.getMessage()
        for record in caplog.records
    )
    assert not manager.is_running("forever")


@pytest.mark.asyncio
async def test_shutdown_with_no_tasks_is_clean(
    caplog: pytest.LogCaptureFixture,
) -> None:
    manager = TaskManager()

    with caplog.at_level(logging.INFO, logger=TM_LOGGER):
        await manager.shutdown()

    assert any(
        "TaskManager shutdown complete" in record.getMessage()
        for record in caplog.records
    )


# ─── Error isolation ─────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_task_exception_is_logged_not_raised(
    caplog: pytest.LogCaptureFixture,
) -> None:
    manager = TaskManager(max_concurrency=5)

    async def boom() -> None:
        raise RuntimeError("boom")

    with caplog.at_level(logging.ERROR, logger=TM_LOGGER):
        await manager.spawn("boom", boom())
        for _ in range(200):
            if not manager.is_running("boom"):
                break
            await asyncio.sleep(0.01)
        await manager.shutdown()

    assert any(
        record.levelno == logging.ERROR and "unhandled error" in record.getMessage()
        for record in caplog.records
    )


@pytest.mark.asyncio
async def test_failure_does_not_affect_sibling_tasks() -> None:
    manager = TaskManager(max_concurrency=5)
    survived = asyncio.Event()

    async def boom() -> None:
        raise RuntimeError("boom")

    async def survivor() -> None:
        await asyncio.sleep(0.01)
        survived.set()

    await manager.spawn("boom", boom())
    await manager.spawn("survivor", survivor())

    await asyncio.wait_for(survived.wait(), timeout=2)
    await manager.shutdown()


# ─── cancel / is_running ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_cancel_stops_named_task_and_ignores_unknown() -> None:
    manager = TaskManager()
    started = asyncio.Event()

    async def sleeper() -> None:
        started.set()
        await asyncio.sleep(3600)

    await manager.spawn("sleeper", sleeper())
    await started.wait()

    manager.cancel("unknown")  # must be a silent no-op
    manager.cancel("sleeper")
    await manager.shutdown()

    assert not manager.is_running("sleeper")


def test_is_running_false_for_unknown_name() -> None:
    manager = TaskManager()
    assert manager.is_running("ghost") is False


def test_invalid_max_concurrency_rejected() -> None:
    with pytest.raises(ValueError):
        TaskManager(max_concurrency=0)


# ─── cancel_and_wait (cooperative cancellation) ──────────────────────────────


@pytest.mark.asyncio
async def test_cancel_and_wait_stops_running_task() -> None:
    manager = TaskManager()
    started = asyncio.Event()

    async def sleeper() -> None:
        started.set()
        await asyncio.sleep(3600)

    await manager.spawn("job", sleeper())
    await started.wait()

    found = await manager.cancel_and_wait("job", timeout=2.0)

    assert found is True
    assert not manager.is_running("job")
    await manager.shutdown()


@pytest.mark.asyncio
async def test_cancel_and_wait_unknown_name_returns_false() -> None:
    manager = TaskManager()
    assert await manager.cancel_and_wait("ghost") is False


@pytest.mark.asyncio
async def test_cancel_and_wait_timeout_on_stubborn_task(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A task that ignores cancellation is abandoned after the timeout —
    ``cancel_and_wait`` still returns True and never raises."""
    manager = TaskManager()
    started = asyncio.Event()
    finished = asyncio.Event()

    async def stubborn() -> None:
        started.set()
        try:
            await asyncio.sleep(3600)
        except asyncio.CancelledError:
            t = asyncio.current_task()
            if t and hasattr(t, "uncancel"):
                t.uncancel()
            await asyncio.sleep(0.3)
        finished.set()

    await manager.spawn("stubborn", stubborn())
    await started.wait()

    with caplog.at_level(logging.WARNING, logger=TM_LOGGER):
        found = await manager.cancel_and_wait("stubborn", timeout=0.05)

    assert found is True
    assert any("abandoning" in record.getMessage() for record in caplog.records)
    assert manager.is_running("stubborn")  # still alive when the timeout hit

    await asyncio.wait_for(finished.wait(), timeout=2)
    await manager.shutdown()


@pytest.mark.asyncio
async def test_cancel_and_wait_never_raises_on_failing_task() -> None:
    manager = TaskManager()
    started = asyncio.Event()

    async def boom_then_die() -> None:
        started.set()
        await asyncio.sleep(3600)

    await manager.spawn("boom", boom_then_die())
    await started.wait()

    found = await manager.cancel_and_wait("boom", timeout=2.0)

    assert found is True
    assert not manager.is_running("boom")
    await manager.shutdown()


# ─── Supervisor tasks bypass the worker semaphore ────────────────────────────


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("playlist:abc", False),
        ("progress:abc", False),
        ("providers:health", False),
        ("recovery:startup", True),
        ("backup:scheduler", True),
        ("request:abc", False),
        ("lyrics:abc", False),
        ("audio:abc", False),
        ("audio:backfill", False),
    ],
)
def test_is_supervisor_classifies_the_task_inventory(name: str, expected: bool) -> None:
    assert is_supervisor(name) is expected


@pytest.mark.asyncio
async def test_supervisors_do_not_consume_worker_slots() -> None:
    """Long-lived supervisors never block the workers they wait for."""
    manager = TaskManager(max_concurrency=1)
    release_supervisors = asyncio.Event()
    worker_done = asyncio.Event()

    async def supervisor() -> None:
        await release_supervisors.wait()

    async def worker() -> None:
        worker_done.set()

    await manager.spawn("backup:scheduler", supervisor())
    for index in range(3):
        await manager.spawn(f"watch:{index}", supervisor(), supervisor=True)
    await manager.spawn("request:child", worker())

    await asyncio.wait_for(worker_done.wait(), timeout=1.0)
    assert manager.is_running("watch:0")

    release_supervisors.set()
    await manager.shutdown()


@pytest.mark.asyncio
async def test_watcher_waiting_on_workers_cannot_deadlock() -> None:
    """A watcher awaiting its children completes even with a single slot."""
    manager = TaskManager(max_concurrency=1)
    children_done = asyncio.Event()
    finished: list[str] = []

    async def child(name: str) -> None:
        finished.append(name)
        if len(finished) == 2:
            children_done.set()

    async def watcher() -> None:
        await manager.spawn("request:child-1", child("child-1"))
        await manager.spawn("request:child-2", child("child-2"))
        await children_done.wait()
        finished.append("watcher")

    await manager.spawn("watch:parent", watcher(), supervisor=True)

    for _ in range(200):
        if "watcher" in finished:
            break
        await asyncio.sleep(0.01)

    assert finished == ["child-1", "child-2", "watcher"]
    await manager.shutdown()


@pytest.mark.asyncio
async def test_an_explicit_supervisor_flag_overrides_the_name_rule() -> None:
    """A task named outside the inventory can still run as a supervisor."""
    manager = TaskManager(max_concurrency=1)
    release = asyncio.Event()
    worker_done = asyncio.Event()

    async def supervisor() -> None:
        await release.wait()

    async def worker() -> None:
        worker_done.set()

    await manager.spawn("extension:loop", supervisor(), supervisor=True)
    await manager.spawn("request:child", worker())

    await asyncio.wait_for(worker_done.wait(), timeout=1.0)
    release.set()
    await manager.shutdown()
