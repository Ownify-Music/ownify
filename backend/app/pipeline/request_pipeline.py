"""What happens to a request once its files are in the library.

:class:`RequestPipeline` owns the request's way from its files to the end of
its life: track rows built from the imported files (with their formats), the
request's quality label, status transitions that never leave a terminal
state, failures with the user's notification, and the background lyrics and
audio polish tasks. Code that brings files into the library builds on it.

Terminal states (``completed``, ``completed_partial``, ``failed``,
``cancelled``) are sticky: every transition is a conditional ``UPDATE`` that
never fires from a terminal state. Silent children (a request with a
``parent_request_id``) are persisted like any other but never notify — their
parent reports for them.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Collection, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.problems import Problem
from app.core.task_manager import TaskManager, audio_task, lyrics_task
from app.core.tg_notifier import TgNotifier, card_track_title, with_track_title
from app.db import repository
from app.db.statuses import (
    STATUS_FAILED,
    STATUS_IMPORTED,
    STATUS_PROCESSING_LYRICS,
    TERMINAL_STATES,
)
from app.pipeline.audio_format import (
    AudioFormat,
    any_lossy,
    audio_quality,
    format_fields,
    read_audio_format,
)
from app.pipeline.retry import can_repeat

if TYPE_CHECKING:
    from app.remote.events import EventSender

logger = logging.getLogger(__name__)


def _read_format_if_file(path: Any) -> AudioFormat | None:
    if not path or not os.path.isfile(str(path)):
        return None
    return read_audio_format(str(path))


async def read_formats(paths: Sequence[Any]) -> list[AudioFormat | None]:
    """The formats of files on disk (``None`` for a missing or unreadable one)."""
    return [await asyncio.to_thread(_read_format_if_file, path) for path in paths]


class RequestPipeline:
    """Persistence, notifications and post-import scheduling of a request."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        notifier: TgNotifier | None = None,
        task_manager: TaskManager | None = None,
        lyrics_service: Any | None = None,
        audio_service: Any | None = None,
        retry_types: Collection[str] = (),
        artists: Any | None = None,
        events: EventSender | None = None,
    ) -> None:
        """Store the collaborators.

        Args:
            session_factory: Async session factory for database access.
            notifier: Push-notifier towards tg_bot; when omitted, lifecycle
                events degrade to log-only messages.
            task_manager: Schedules the lyrics and audio polish tasks; when
                omitted (or no service is given) scheduling is only logged.
            lyrics_service: Runs the lyrics pipeline of a request.
            audio_service: Runs the audio polish of a request (task
                ``audio:{request_id}``).
            retry_types: Source types a failed request of which can be
                repeated from its input.
            artists: Told about the artist of every imported album
                (``remember(name, album)``).
            events: Tells the module containers about every import.
        """
        self._session_factory = session_factory
        self._notifier = notifier
        self._task_manager = task_manager
        self._lyrics_service = lyrics_service
        self._audio_service = audio_service
        self._retry_types = frozenset(retry_types)
        self._artists = artists
        self._events = events

    # ─── Imported files ───────────────────────────────────────────────────────

    async def _store_quality(
        self,
        request_id: str,
        formats: Sequence[AudioFormat | None],
        *,
        lossy: bool | None = None,
    ) -> None:
        """Persist the request's quality label and lossy flag from its files."""
        async with self._session_factory() as session:
            await repository.update_request_quality(
                session,
                request_id,
                audio_quality(formats),
                any_lossy(formats) if lossy is None else lossy,
            )

    async def _upsert_imported_tracks(
        self,
        request_id: str,
        imported: Sequence[Any],
        artist_name: str | None,
        album_name: str | None,
    ) -> None:
        """Build track rows from ``ImportedTrack`` objects and upsert them."""
        tracks_data: list[dict[str, Any]] = []
        for track in imported:
            tracks_data.append(
                {
                    "title": track.title,
                    "artist_name": getattr(track, "artist_name", None) or artist_name,
                    "album_name": album_name,
                    "track_number": track.track_number,
                    "disc_number": getattr(track, "disc_number", None),
                    "file_path": track.file_path,
                    "duration": track.duration,
                    "isrc": getattr(track, "isrc", None),
                    **format_fields(getattr(track, "format", None)),
                }
            )
        if not tracks_data:
            return
        async with self._session_factory() as session:
            await repository.upsert_tracks_from_webhook(
                session, request_id, tracks_data
            )

    async def finish_import(
        self,
        request_id: str,
        imported: Sequence[Any],
        artist_name: str | None,
        album_name: str | None,
        *,
        translate: bool = True,
        polish: bool = True,
    ) -> bool:
        """Take an ``importing`` request whose files are in the library onward.

        Writes the track rows and the quality label, walks ``imported →
        processing_lyrics`` and schedules the lyrics and audio polish tasks.
        ``False`` when the request vanished or became terminal on the way.

        Without ``translate`` the lyrics are kept as they are found; without
        ``polish`` the caller schedules the two tasks later (:meth:`polish`).
        """
        await self._upsert_imported_tracks(
            request_id, imported, artist_name, album_name
        )
        if not translate:
            async with self._session_factory() as session:
                await repository.set_tracks_wanted(session, request_id, ())
        await self._store_quality(
            request_id, [getattr(track, "format", None) for track in imported]
        )
        for status in (STATUS_IMPORTED, STATUS_PROCESSING_LYRICS):
            if not await self._set_status(request_id, status):
                logger.warning(
                    "finish_import: request %s lost or terminal before %s",
                    request_id,
                    status,
                )
                return False
        if polish:
            await self.polish(request_id)
        return True

    async def polish(self, request_id: str) -> None:
        """Schedule the lyrics and the loudness of an imported request."""
        await self._schedule_lyrics(request_id)
        await self._schedule_audio(request_id)

    # ─── Retranslate scheduling ───────────────────────────────────────────────

    async def schedule_retranslate(
        self,
        request_id: str,
        overrides: Mapping[str, Any] | None = None,
        is_retranslate: bool = True,
        single_track_id: int | None = None,
    ) -> None:
        """Schedule a re-run of the lyrics pipeline for an existing request.

        The caller (the retranslate endpoint) is responsible for validating
        the request state, resetting track rows, and persisting the
        ``processing_lyrics`` status before invoking this method.

        Args:
            request_id: The UUID hex id of the request to re-process.
            overrides: Optional per-run ``target_language`` / ``mode``
                overrides; ``None`` values fall back to the configured
                settings and are never persisted globally.
            is_retranslate: Marks the run as user-requested; reflected in the
                ``lyrics_completed`` notification payload.
            single_track_id: Set when the re-run was requested for ONE track;
                the pipeline then closes with ``lyrics_track_retried``
                instead of the album-wide summary. ``None`` = album re-run.
        """
        if self._task_manager is None or self._lyrics_service is None:
            logger.warning(
                "schedule_retranslate: lyrics pipeline not wired; request=%s not scheduled",
                request_id,
            )
            return
        await self._task_manager.spawn(
            lyrics_task(request_id),
            self._lyrics_service.process_album_lyrics(
                request_id,
                overrides=overrides,
                is_retranslate=is_retranslate,
                single_track_id=single_track_id,
            ),
        )

    # ─── Persistence helpers ──────────────────────────────────────────────────

    async def _load_request(self, request_id: str) -> Any | None:
        """Load a request row, or ``None`` when absent."""
        async with self._session_factory() as session:
            return await repository.get_request(session, request_id)

    async def _set_status(
        self,
        request_id: str,
        status: str,
        error: str | None = None,
        *,
        error_code: str | None = None,
        error_params: Mapping[str, Any] | None = None,
    ) -> bool:
        """Persist a transition; ``False`` when the request vanished or is terminal.

        Terminal states are sticky at the database level: the write is a
        conditional ``UPDATE`` that never fires from a terminal state, so a
        cancel landing between a snapshot check and this write is never
        overwritten.
        """
        async with self._session_factory() as session:
            request = await repository.update_request_status(
                session,
                request_id,
                status,
                error=error,
                error_code=error_code,
                error_params=error_params,
                never_from=TERMINAL_STATES,
            )
            return request is not None

    async def _fail(
        self,
        request_id: str,
        *,
        stage: str,
        message: str,
        code: str = Problem.UNEXPECTED,
        params: Mapping[str, Any] | None = None,
    ) -> None:
        """Persist a failed state, record the error, and notify the user.

        ``message`` is English and goes to the logs; ``code`` with ``params``
        is what the clients show in the user's language.

        The payload echoes the Living Status Card coordinates stored on the
        request row so the bot can edit the card instead of sending a new
        message. Silent children (``parent_request_id`` set) skip the
        notification send — the persist still happens.
        """
        if not await self._set_status(
            request_id,
            STATUS_FAILED,
            error=message,
            error_code=str(code),
            error_params=params,
        ):
            logger.info(
                "_fail: request %s vanished or already terminal; failure "
                "(%s) not persisted or notified",
                request_id,
                message,
            )
            return

        request = await self._load_request(request_id)
        if request is None:
            logger.warning(
                "_fail: request %s vanished; notification suppressed", request_id
            )
            return

        if request.parent_request_id is not None:
            logger.info(
                "_fail: request %s is a silent child; request_failed "
                "notification suppressed (error=%s)",
                request_id,
                message,
            )
            return

        payload = with_track_title(
            {
                "artist_name": request.artist_name,
                "album_name": request.album_name,
                "stage": stage,
                "error": message,
                "error_code": str(code),
                "error_params": dict(params) if params else None,
                "can_retry": await self._can_retry(request),
                "telegram_chat_id": request.telegram_chat_id,
                "telegram_message_id": request.telegram_message_id,
            },
            card_track_title(request),
        )
        await self._notify(request, "request_failed", payload)
        logger.info(
            "request_failed: request=%s stage=%s error=%s", request_id, stage, message
        )

    async def _can_retry(self, request: Any) -> bool:
        """Whether the user may repeat the failed ``request``."""
        if can_repeat(request, self._retry_types):
            return True
        async with self._session_factory() as session:
            return await repository.count_tracks_with_files(session, request.id) > 0

    # ─── Notification delivery ────────────────────────────────────────────────

    async def _notify(
        self,
        request: Any,
        notification_type: str,
        payload: Mapping[str, Any],
    ) -> None:
        """Push one notification through the injected notifier (best effort)."""
        if self._notifier is None:
            logger.info(
                "would notify: %s request=%s payload=%s",
                notification_type,
                request.id,
                dict(payload),
            )
            return

        try:
            await self._notifier.notify(
                telegram_user_id=int(request.telegram_user_id),
                notification_type=notification_type,
                request_id=str(request.id),
                payload=dict(payload),
            )
        except Exception:  # noqa: BLE001 - a broken bot must never stall a request
            logger.exception(
                "notifier failed: type=%s request=%s",
                notification_type,
                getattr(request, "id", "<unknown>"),
            )

    async def _schedule_lyrics(self, request_id: str) -> None:
        """Schedule the lyrics pipeline for a request on the shared task manager."""
        if self._task_manager is None or self._lyrics_service is None:
            logger.info("would schedule lyrics pipeline: request=%s", request_id)
            return
        await self._task_manager.spawn(
            lyrics_task(request_id),
            self._lyrics_service.process_album_lyrics(request_id),
        )

    async def _schedule_audio(self, request_id: str) -> None:
        """Spawn the parallel audio polish task ``audio:{request_id}``.

        ``TaskManager.spawn`` is a no-op when the task is already running, so
        double spawns across import points are safe. The audio pipeline is
        idempotent (the ``audio_analyzed_at`` marker) and never touches the
        request state machine. This is also the point every import passes, so
        the artist is remembered and the containers are told here.
        """
        await self._remember_artist(request_id)
        if self._events is not None:
            await self._events.imported(request_id)
        await self.measure(request_id)

    async def measure(self, request_id: str) -> None:
        """Spawn the loudness task alone, for files that were replaced."""
        if self._task_manager is None or self._audio_service is None:
            logger.info("would schedule audio polish: request=%s", request_id)
            return
        await self._task_manager.spawn(
            audio_task(request_id), self._audio_run(request_id, self._audio_service)
        )

    async def _remember_artist(self, request_id: str) -> None:
        """Let the artist service read about the artist when it has time."""
        if self._artists is None:
            return
        request = await self._load_request(request_id)
        if request is not None:
            self._artists.remember(request.artist_name, request.album_name)

    async def _audio_run(self, request_id: str, audio_service: Any) -> None:
        """What the audio task of a request does."""
        await audio_service.process_album_audio(request_id)
