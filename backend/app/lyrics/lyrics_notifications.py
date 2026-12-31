"""Notifications of an album lyrics run.

:class:`LyricsNotifier` sends the run's envelopes through the
:class:`~app.core.tg_notifier.TgNotifier`: ``lyrics_started``, the closing
``lyrics_completed`` (album summary) or ``lyrics_track_retried`` (a run
started for one track), and ``request_failed`` for a crashed run. Every
payload echoes the nullable Living Status Card coordinates. Without a
notifier the envelopes are logged instead; a broken bot never stalls the
pipeline. Silent playlist children are filtered by the caller, except for the
crash notification, which re-reads the request and checks it here.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.problems import Problem
from app.core.tg_notifier import TgNotifier, card_track_title, with_track_title
from app.db import repository
from app.db.lyrics_statuses import LYRICS_PENDING
from app.db.models import Request, Track

logger = logging.getLogger(__name__)

_STAGE_LYRICS = "lyrics"
ArtistKnown = Callable[[str | None], Awaitable[bool]]
Estimate = Callable[[], Awaitable[dict[str, Any]]]
# stored on the request and sent when a run crashed
PIPELINE_FAILED_ERROR = "lyrics pipeline failed: unexpected error"


@dataclass(frozen=True)
class LyricsRun:
    """Which request a run is about, whose it is, and where its card stands."""

    request_id: str
    telegram_user_id: int
    artist_name: str | None
    album_name: str | None
    track_title: str | None
    telegram_chat_id: int | None
    telegram_message_id: int | None
    # a part of a playlist: the playlist reports
    silent: bool
    is_retranslate: bool = False
    # the one track a retry is about
    single_track_id: int | None = None

    @classmethod
    def of(
        cls, request: Request, is_retranslate: bool, single_track_id: int | None
    ) -> LyricsRun:
        return cls(
            request_id=str(request.id),
            telegram_user_id=int(request.telegram_user_id),
            artist_name=request.artist_name,
            album_name=request.album_name,
            track_title=card_track_title(request),
            telegram_chat_id=request.telegram_chat_id,
            telegram_message_id=request.telegram_message_id,
            silent=request.parent_request_id is not None,
            is_retranslate=is_retranslate,
            single_track_id=single_track_id,
        )


class LyricsNotifier:
    """Send the notifications of a lyrics run.

    Args:
        session_factory: Async session factory (the retried track and a
            crashed request are re-read).
        notifier: Best-effort notifier towards tg_bot; ``None`` logs instead.
        translation_enabled: Reported as ``translation_available`` in
            ``lyrics_completed``.
        artist_known: Whether there is something to tell about the artist of
            a name; reported once, not after a repeated run.
        estimate: What the translation of one track is likely to take; told
            when some tracks were left untranslated.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        notifier: TgNotifier | None,
        *,
        translation_enabled: bool,
        completed_fields: Sequence[Callable[[Any], Mapping[str, Any]]] = (),
        artist_known: ArtistKnown | None = None,
        estimate: Estimate | None = None,
    ) -> None:
        """Keep the collaborators."""
        self._session_factory = session_factory
        self._notifier = notifier
        self.translation_enabled = translation_enabled
        self._completed_fields = tuple(completed_fields)
        self._artist_known = artist_known
        self._estimate = estimate

    async def started(self, run: LyricsRun, total_tracks: int) -> None:
        """Push the ``lyrics_started`` envelope through the notifier."""
        if self._notifier is None:
            logger.info(
                "would notify: lyrics_started request=%s total_tracks=%d",
                run.request_id,
                total_tracks,
            )
            return
        try:
            await self._notifier.notify_lyrics_started(
                telegram_user_id=run.telegram_user_id,
                request_id=run.request_id,
                artist_name=run.artist_name,
                album_name=run.album_name,
                total_tracks=total_tracks,
                telegram_chat_id=run.telegram_chat_id,
                telegram_message_id=run.telegram_message_id,
                track_title=run.track_title,
            )
        except Exception:
            logger.warning(
                "Failed to send lyrics_started notification for %s", run.request_id
            )

    async def completion(
        self, run: LyricsRun, final_status: str, counts: Mapping[str, int]
    ) -> None:
        """Route the run's closing notification to the envelope that fits it.

        A run started for ONE track reports that track
        (``lyrics_track_retried``) — the album-wide summary would be
        misleading when a single track was re-run. Every other run reports
        the album summary (``lyrics_completed``). A single-track run whose
        track row vanished degrades to the album summary so the user still
        learns the run's outcome.
        """
        if run.single_track_id is not None and await self._track_retried(
            run, run.single_track_id
        ):
            return
        await self._album_summary(run, final_status, counts)

    async def _track_retried(self, run: LyricsRun, track_id: int) -> bool:
        """Push the ``lyrics_track_retried`` envelope for a one-track run.

        The track row is re-read here so the payload carries the OUTCOME the
        retry produced (``lyrics_status``) rather than the pending status it
        started from, together with the human-facing ``track_number`` the
        user asked about.

        Returns:
            ``True`` when the per-track envelope was delivered, ``False``
            when the track row is gone — the caller then falls back to the
            album summary.
        """
        async with self._session_factory() as session:
            track = await session.get(Track, track_id)
        if track is None:
            logger.warning(
                "lyrics pipeline: retried track %s vanished for request=%s; "
                "falling back to the album summary",
                track_id,
                run.request_id,
            )
            return False

        track_number = int(track.track_number or 0)
        lyrics_status = track.lyrics_status or LYRICS_PENDING

        if self._notifier is None:
            logger.info(
                "would notify: lyrics_track_retried request=%s track_number=%d "
                "track_title=%s lyrics_status=%s",
                run.request_id,
                track_number,
                track.title,
                lyrics_status,
            )
            return True

        try:
            await self._notifier.notify_lyrics_track_retried(
                telegram_user_id=run.telegram_user_id,
                request_id=run.request_id,
                artist_name=run.artist_name,
                album_name=run.album_name,
                track_number=track_number,
                track_title=track.title,
                lyrics_status=lyrics_status,
                telegram_chat_id=run.telegram_chat_id,
                telegram_message_id=run.telegram_message_id,
            )
        except Exception:  # noqa: BLE001 - a broken bot must never stall the pipeline
            logger.exception(
                "notifier failed: lyrics_track_retried request=%s", run.request_id
            )
        return True

    async def _album_summary(
        self, run: LyricsRun, final_status: str, counts: Mapping[str, int]
    ) -> None:
        """Push the ``lyrics_completed`` envelope through the notifier.

        The payload carries the files' quality (``audio_quality``, ``lossy``)
        so the card can say when only a lossy format was found; the
        extensions add their own fields (``completed_fields``).
        """
        async with self._session_factory() as session:
            request = await repository.get_request(session, run.request_id)
            extra: dict[str, Any] = {}
            if request is not None:
                for fields in self._completed_fields:
                    extra.update(fields(request))
        payload: dict[str, Any] = {
            "artist_name": run.artist_name,
            "album_name": run.album_name,
            **counts,
            "status": final_status,
            "retranslate": run.is_retranslate,
            "translation_available": self.translation_enabled,
            "audio_quality": request.audio_quality if request else None,
            "lossy": bool(request.lossy) if request else False,
            "estimate": await self._estimate_of(counts),
            "artist_known": not run.is_retranslate
            and await self._is_artist_known(run.artist_name),
            "telegram_chat_id": run.telegram_chat_id,
            "telegram_message_id": run.telegram_message_id,
            **extra,
        }
        payload = with_track_title(payload, card_track_title(request))
        if self._notifier is None:
            logger.info(
                "would notify: lyrics_completed request=%s payload=%s",
                run.request_id,
                payload,
            )
            return
        try:
            await self._notifier.notify(
                telegram_user_id=run.telegram_user_id,
                notification_type="lyrics_completed",
                request_id=run.request_id,
                payload=payload,
            )
        except Exception:  # noqa: BLE001 - a broken bot must never stall the pipeline
            logger.exception(
                "notifier failed: lyrics_completed request=%s", run.request_id
            )

    async def _estimate_of(self, counts: Mapping[str, int]) -> dict[str, Any] | None:
        """What a track would take that can still be translated."""
        if (
            self._estimate is None
            or not self.translation_enabled
            or not counts.get("untranslated_tracks")
        ):
            return None
        try:
            return await self._estimate()
        except Exception:  # noqa: BLE001 - the summary matters more
            logger.exception("no estimate for the translation")
            return None

    async def _is_artist_known(self, artist_name: str | None) -> bool:
        return self._artist_known is not None and await self._artist_known(artist_name)

    async def failure(self, request_id: str) -> None:
        """Push a ``request_failed`` notification for a crashed pipeline."""
        async with self._session_factory() as session:
            request = await repository.get_request(session, request_id)
        if request is None:
            logger.warning("lyrics failure: request %s vanished", request_id)
            return
        if request.parent_request_id is not None:
            logger.info(
                "lyrics failure: request %s is a silent playlist child; "
                "request_failed notification suppressed",
                request_id,
            )
            return
        payload = with_track_title(
            {
                "artist_name": request.artist_name,
                "album_name": request.album_name,
                "stage": _STAGE_LYRICS,
                "error": PIPELINE_FAILED_ERROR,
                "error_code": str(Problem.UNEXPECTED),
                "error_params": None,
                # its files are in the library
                "can_retry": True,
                "telegram_chat_id": request.telegram_chat_id,
                "telegram_message_id": request.telegram_message_id,
            },
            card_track_title(request),
        )
        if self._notifier is None:
            logger.warning(
                "would notify: request_failed request=%s payload=%s",
                request_id,
                payload,
            )
            return
        try:
            await self._notifier.notify(
                telegram_user_id=int(request.telegram_user_id),
                notification_type="request_failed",
                request_id=request_id,
                payload=payload,
            )
        except Exception:  # noqa: BLE001
            logger.exception("notifier failed: request_failed request=%s", request_id)
