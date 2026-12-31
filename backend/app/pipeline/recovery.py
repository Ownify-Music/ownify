"""Startup recovery: re-attach interrupted work after a backend restart.

Runs as the named task ``recovery:startup`` once the application and its
extensions are wired — the app serves traffic while recovery works. It adds
no states or transitions; it re-drives the existing ones from the request
rows.

- **lyrics resume:** ``processing_lyrics`` / ``imported`` rows get
  ``lyrics:{id}`` re-spawned — the lyrics pipeline is idempotent (tracks with
  a non-pending ``lyrics_status`` are skipped and existing lyrics files on
  disk are adopted), so a plain re-run without overrides is always safe; the
  parallel ``audio:{id}`` polish task is re-spawned alongside it (the
  ``audio_analyzed_at`` marker makes a resume skip completed tracks);
- **extensions:** every recovery handler an extension registered runs next,
  in loading order.

``RECOVERY_ENABLED=false`` skips the whole pass; every spawn is preceded by a
``TaskManager.is_running`` guard; the pass never raises — a failing request
or handler is logged at ERROR and the pass continues.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.core.task_manager import TaskManager, audio_task, lyrics_task

logger = logging.getLogger(__name__)

LYRICS_RESUME_STATUSES = ("processing_lyrics", "imported")
# Parents whose members are taken onward by their owner, a few at a time:
# an import of a large archive (app.inbox.polishing).
OWN_PACE_PREFIX = "inbox:"


@dataclass
class RecoveryReport:
    """Counters of the core recovery pass."""

    resumed_lyrics: int = 0


class StartupRecovery:
    """Resume interrupted lyrics and audio work, then the extensions' work.

    Args:
        session_factory: Async session factory for all database access.
        repository_module: The ``app.db.repository`` module (injected, not
            imported, so tests can substitute a spy).
        task_manager: Shared named-task manager; ``spawn`` dedupes by name.
        lyrics_service: Re-drives ``lyrics:{id}``.
        settings: Runtime configuration (``recovery_enabled`` switch).
        audio_service: Re-drives ``audio:{id}`` alongside the lyrics resume.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        repository_module: Any,
        task_manager: TaskManager,
        lyrics_service: Any,
        settings: Settings,
        audio_service: Any | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._repository = repository_module
        self._task_manager = task_manager
        self._lyrics_service = lyrics_service
        self._settings = settings
        self._audio_service = audio_service

    async def run(
        self, handlers: Sequence[Callable[[], Awaitable[Any]]] = ()
    ) -> RecoveryReport:
        """Resume lyrics, then run every extension handler; never raises."""
        report = RecoveryReport()
        if not self._settings.recovery_enabled:
            logger.info("startup recovery disabled")
            return report
        await self._resume_lyrics(report)
        for handler in handlers:
            try:
                await handler()
            except Exception:  # noqa: BLE001 - one extension must not stop the pass
                logger.exception("recovery: an extension's recovery failed")
        logger.info("startup recovery report: %s", report)
        return report

    async def _resume_lyrics(self, report: Any) -> None:
        """Re-spawn ``lyrics:{id}`` (and ``audio:{id}``) for interrupted pipelines.

        The lyrics pipeline is idempotent: tracks with a non-pending
        ``lyrics_status`` are skipped and existing lyrics files on disk are
        adopted, so the run uses no overrides and is not a retranslate. The
        audio pipeline is re-spawned alongside it — its ``audio_analyzed_at``
        marker makes a resume skip completed tracks.
        """
        async with self._session_factory() as session:
            requests = await self._repository.list_requests_by_statuses(
                session, list(LYRICS_RESUME_STATUSES)
            )
        for request in requests:
            if (request.parent_request_id or "").startswith(OWN_PACE_PREFIX):
                continue
            try:
                task_name = lyrics_task(request.id)
                if self._task_manager.is_running(task_name):
                    logger.info(
                        "recovery: lyrics task %s already running; skipping",
                        task_name,
                    )
                else:
                    await self._task_manager.spawn(
                        task_name,
                        self._lyrics_service.process_album_lyrics(request.id),
                    )
                    report.resumed_lyrics += 1
                    logger.info(
                        "recovery: resumed lyrics pipeline for request=%s", request.id
                    )
                await self._respawn_audio(str(request.id))
            except Exception:  # noqa: BLE001 - one failure must not abort the pass
                logger.exception(
                    "recovery: failed to resume lyrics for request=%s", request.id
                )

    async def _respawn_audio(self, request_id: str) -> None:
        """Re-spawn task ``audio:{id}`` guarded against double spawns."""
        if self._audio_service is None:
            logger.info(
                "recovery: audio service not wired; request=%s not re-spawned",
                request_id,
            )
            return
        task_name = audio_task(request_id)
        if self._task_manager.is_running(task_name):
            logger.info("recovery: %s already running; skipping", task_name)
            return
        await self._task_manager.spawn(
            task_name, self._audio_service.process_album_audio(request_id)
        )
        logger.info("recovery: re-spawned audio polish for request=%s", request_id)
