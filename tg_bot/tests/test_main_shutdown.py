"""Shutdown of the bot entrypoint: one stop signal stops both halves."""

from __future__ import annotations

import asyncio
import os
import signal
from typing import Any

import pytest

from app.internal_api.delivery import drain_deliveries
from app.main import install_stop_signals, run_until_stopped


class _FakeServer:
    def __init__(self) -> None:
        self.should_exit = False

    async def serve(self) -> None:
        while not self.should_exit:
            await asyncio.sleep(0.01)


class _FakeDispatcher:
    def __init__(self) -> None:
        self.stop = asyncio.Event()
        self.stop_calls = 0

    async def poll(self) -> None:
        await self.stop.wait()

    async def stop_polling(self) -> None:
        self.stop_calls += 1
        self.stop.set()


@pytest.mark.asyncio
async def test_stop_event_stops_polling_and_the_server() -> None:
    dispatcher, server, stop = _FakeDispatcher(), _FakeServer(), asyncio.Event()
    polling = asyncio.create_task(dispatcher.poll())
    serving = asyncio.create_task(server.serve())

    stop.set()
    await asyncio.wait_for(
        run_until_stopped(dispatcher, server, polling, serving, stop), timeout=2
    )  # type: ignore[arg-type]

    assert server.should_exit is True
    assert dispatcher.stop_calls == 1
    assert polling.done() and serving.done()


@pytest.mark.asyncio
async def test_a_crashed_half_stops_the_other_and_is_re_raised() -> None:
    dispatcher, server, stop = _FakeDispatcher(), _FakeServer(), asyncio.Event()

    async def _crash() -> None:
        raise RuntimeError("polling crashed")

    polling = asyncio.create_task(_crash())
    serving = asyncio.create_task(server.serve())

    with pytest.raises(RuntimeError, match="polling crashed"):
        await asyncio.wait_for(
            run_until_stopped(dispatcher, server, polling, serving, stop), timeout=2
        )  # type: ignore[arg-type]

    assert server.should_exit is True
    assert serving.done()


@pytest.mark.asyncio
async def test_sigterm_sets_the_stop_event() -> None:
    stop = asyncio.Event()
    install_stop_signals(stop)
    try:
        os.kill(os.getpid(), signal.SIGTERM)
        await asyncio.wait_for(stop.wait(), timeout=2)
    finally:
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.remove_signal_handler(sig)


@pytest.mark.asyncio
async def test_drain_waits_for_deliveries_and_cancels_stragglers() -> None:
    finished: list[str] = []

    async def _quick() -> None:
        await asyncio.sleep(0.01)
        finished.append("quick")

    async def _stuck() -> None:
        await asyncio.sleep(10)

    tasks: set[asyncio.Task[Any]] = {
        asyncio.create_task(_quick()),
        asyncio.create_task(_stuck()),
    }

    await drain_deliveries(tasks, timeout=0.2)

    assert finished == ["quick"]
    assert all(task.done() for task in tasks)
