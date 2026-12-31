"""Named asyncio background tasks with bounded concurrency.

Fire-and-forget jobs run as named ``asyncio.Task`` objects tracked by this
manager. A semaphore caps how many WORKER task bodies execute
simultaneously; ``shutdown`` cancels everything and waits for completion
without ever crashing the process.

Task-name inventory — workers (bounded by the semaphore): ``request:{id}``
(request processing), ``lyrics:{id}`` (lyrics pipeline), ``audio:{id}``
(parallel audio polish), ``audio:backfill``. Supervisors (not
bounded): ``recovery:startup``, ``backup:scheduler`` (endless loop), and every
task an extension spawns with ``supervisor=True``. Supervisors spend nearly
all their life asleep or waiting on workers; letting them hold a worker slot
would let a handful of watchers starve — or deadlock — the very workers they
wait for.

``cancel_and_wait`` implements the cooperative-cancellation handshake: it
cancels the named task and awaits its actual death (bounded by a timeout) so
callers can persist terminal state only after the owning task stopped —
closing the race where a dying task overwrites the fresh state.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Coroutine
from typing import Any

from app.core.journal import working_on

logger = logging.getLogger(__name__)

# Name prefixes of supervisory tasks that run outside the worker semaphore.
# Extensions name their own supervisors: ``spawn(..., supervisor=True)``.
SUPERVISOR_PREFIXES: tuple[str, ...] = ("recovery:", "backup:")
# ``<prefix>:{request id}``: tasks that work on one request
_REQUEST_PREFIXES = frozenset({"request", "lyrics", "audio", "playlist"})


def lyrics_task(request_id: object) -> str:
    """Name of the task that finds and translates the lyrics of a request."""
    return f"lyrics:{request_id}"


def audio_task(request_id: object) -> str:
    """Name of the task that measures the files of a request."""
    return f"audio:{request_id}"


def _request_of(name: str) -> str | None:
    """The request a task works on, by its name."""
    prefix, _, rest = name.partition(":")
    # "audio:backfill" and the like work on many
    return rest if prefix in _REQUEST_PREFIXES and len(rest) >= 32 else None


def is_supervisor(name: str) -> bool:
    """Return ``True`` when ``name`` belongs to a supervisory (unbounded) task."""
    return name.startswith(SUPERVISOR_PREFIXES)


class TaskManager:
    """Registry of named background tasks; worker tasks share a semaphore."""

    def __init__(self, max_concurrency: int = 10) -> None:
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be >= 1")
        self.max_concurrency = max_concurrency
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._tasks: dict[str, asyncio.Task[None]] = {}
        # those that run all the time and only start others
        self._supervisors: set[str] = set()

    async def spawn(
        self,
        name: str,
        coro: Coroutine[Any, Any, None],
        supervisor: bool | None = None,
    ) -> None:
        """Schedule ``coro`` as a named task unless ``name`` is already running.

        ``supervisor`` overrides the name-prefix rule of :func:`is_supervisor`
        (tasks whose names the core does not know say it themselves).
        """
        if self.is_running(name):
            logger.warning("task %r already running; duplicate spawn ignored", name)
            coro.close()  # avoid "coroutine was never awaited" warnings
            return
        unbounded = is_supervisor(name) if supervisor is None else supervisor
        if unbounded:
            self._supervisors.add(name)
        self._tasks[name] = asyncio.create_task(
            self._run(name, coro, unbounded), name=name
        )
        logger.info("task %r spawned", name)

    async def _run(
        self, name: str, coro: Coroutine[Any, Any, None], unbounded: bool
    ) -> None:
        """Execute one task body; log failures instead of raising.

        Worker bodies wait for a semaphore slot; supervisor bodies start
        immediately and never hold a slot.
        """
        try:
            with working_on(request_id=_request_of(name)):
                if unbounded:
                    await coro
                else:
                    async with self._semaphore:
                        await coro
        except asyncio.CancelledError:
            logger.info("task %r cancelled", name)
            coro.close()
            raise
        except Exception:
            logger.exception("task %r failed with an unhandled error", name)
        finally:
            self._tasks.pop(name, None)
            self._supervisors.discard(name)

    @property
    def active(self) -> int:
        """How many tasks do or await work, without the supervisors."""
        return len(self._tasks.keys() - self._supervisors)

    def cancel(self, name: str) -> None:
        """Request cancellation of the task registered under ``name`` (no-op if absent)."""
        task = self._tasks.get(name)
        if task is not None and not task.done():
            task.cancel()

    async def cancel_and_wait(self, name: str, timeout: float = 2.0) -> bool:
        """Cancel the named task and await its completion within ``timeout``.

        Returns ``True`` when a live task was found (and cancellation was
        requested), ``False`` when the name was not running. Never raises: a
        task that ignores cancellation for the full timeout is logged at
        WARNING and abandoned — its sticky-terminal guards make any late
        writes harmless.
        """
        task = self._tasks.get(name)
        if task is None or task.done():
            return False
        task.cancel()
        done, pending = await asyncio.wait([task], timeout=timeout)
        if task in pending:
            logger.warning(
                "task %r did not finish within %.1fs after cancellation; "
                "abandoning it (late writes are guarded by sticky terminals)",
                name,
                timeout,
            )
        else:
            try:
                exc = task.exception()
                if exc is not None and not isinstance(exc, asyncio.CancelledError):
                    logger.exception(
                        "task %r raised while awaiting cancellation",
                        name,
                        exc_info=exc,
                    )
                else:
                    logger.info("task %r confirmed cancelled", name)
            except asyncio.CancelledError:
                logger.info("task %r confirmed cancelled", name)
        return True

    def is_running(self, name: str) -> bool:
        """Return True while a live (not done) task exists under ``name``."""
        task = self._tasks.get(name)
        return task is not None and not task.done()

    def any_running(self, prefix: str) -> bool:
        """Whether a live task has a name of ``<prefix>:<what>``."""
        return any(
            name.startswith(f"{prefix}:") and not task.done()
            for name, task in self._tasks.items()
        )

    async def shutdown(self) -> None:
        """Cancel every running task and await their completion."""
        tasks = [task for task in self._tasks.values() if not task.done()]
        for task in tasks:
            task.cancel()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for result in results:
            if isinstance(result, BaseException) and not isinstance(
                result, asyncio.CancelledError
            ):
                logger.error("task raised during shutdown: %r", result)
        self._tasks.clear()
        logger.info("TaskManager shutdown complete")
