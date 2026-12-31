"""REST endpoints for the lyrics of a request: retranslate, preview, retry.

``POST /requests/{id}/retranslate`` re-runs the lyrics of a finished request
(a playlist parent re-runs every finished child), ``GET
/requests/{id}/tracks/{n}/lyrics`` previews one track's lyrics file and
``POST /requests/{id}/tracks/{n}/retry-lyrics`` re-runs one track. What a run
does and when it is refused: :mod:`app.pipeline.lyrics_rerun`.
"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.limits import Limits
from app.access.owners import ensure_owner
from app.api.deps import (
    enforce_translation_limit,
    get_limits,
    get_lyrics_preview_max_lines,
    get_request_pipeline,
    get_session_factory,
    get_task_manager,
    get_user_settings_service,
    verify_internal_token,
)
from app.api.lyrics_schemas import (
    RetranslateRequest,
    RetranslateResponse,
    RetryLyricsResponse,
    TrackLyricsPreviewResponse,
)
from app.core.problems import Problem, ProblemError
from app.core.task_manager import TaskManager
from app.db import repository
from app.db.lyrics_statuses import LYRICS_PENDING
from app.db.statuses import STATUS_PROCESSING_LYRICS
from app.lyrics.lyrics_reader import read_lyrics_preview
from app.pipeline.lyrics_rerun import LyricsRerun, RerunOptions
from app.pipeline.request_pipeline import RequestPipeline
from app.user_settings.service import UserSettingsService

router = APIRouter(tags=["requests"])


class LyricsRuns:
    """Lyrics runs a person asks for, collected by FastAPI for every route."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession] = Depends(
            get_session_factory
        ),
        task_manager: TaskManager | None = Depends(get_task_manager),
        pipeline: RequestPipeline | None = Depends(get_request_pipeline),
        user_settings: UserSettingsService = Depends(get_user_settings_service),
        limits: Limits | None = Depends(get_limits),
    ) -> None:
        self._session_factory = session_factory
        self._rerun = LyricsRerun(session_factory, task_manager, pipeline)
        self._user_settings = user_settings
        self._limits = limits

    async def retranslate(
        self,
        request_id: str,
        body: RetranslateRequest,
        card: tuple[int, int] | None = None,
    ) -> RetranslateResponse:
        """Run the lyrics of the user's request again."""
        async with self._session_factory() as session:
            row = await repository.get_request(session, request_id)
        if row is None:
            raise ProblemError(
                status.HTTP_404_NOT_FOUND,
                Problem.REQUEST_NOT_FOUND,
                "Request not found",
            )
        ensure_owner(row, body.telegram_user_id)
        await enforce_translation_limit(self._limits, body.telegram_user_id)
        done = await self._rerun.request(row, _options(body), card=card)
        await self._remember_language(body)
        return RetranslateResponse(
            request_id=done.request_id,
            status=STATUS_PROCESSING_LYRICS,
            reprocessed_tracks=done.reprocessed,
            skipped_tracks=done.skipped,
            edited_tracks=done.edited,
        )

    async def retry_track(
        self, request_id: str, track_number: int, body: RetranslateRequest
    ) -> RetryLyricsResponse:
        """Run the lyrics of one track again."""
        await enforce_translation_limit(self._limits, body.telegram_user_id)
        track_id = await self._rerun.track(
            request_id, track_number, body.telegram_user_id, _options(body)
        )
        await self._remember_language(body)
        return RetryLyricsResponse(
            request_id=request_id,
            track_id=track_id,
            track_number=track_number,
            status=STATUS_PROCESSING_LYRICS,
        )

    async def _remember_language(self, body: RetranslateRequest) -> None:
        """Offer a language that was asked for once first in the pickers."""
        if body.target_language:
            await self._user_settings.remember_language(
                body.telegram_user_id, body.target_language
            )


def _options(body: RetranslateRequest) -> RerunOptions:
    return RerunOptions(
        target_language=body.target_language,
        mode=body.mode,
        force=body.force,
        tracks=body.tracks,
        replace_edited=body.replace_edited,
    )


@router.post(
    "/requests/{request_id}/retranslate",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RetranslateResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def retranslate_request(
    request_id: str, body: RetranslateRequest, runs: LyricsRuns = Depends()
) -> RetranslateResponse:
    """Reset tracks and schedule a re-run of the lyrics pipeline.

    Only the request's owner may re-run it (``403`` otherwise). ``409`` while
    a run is under way, before the request has ended, and when it has no
    imported track. A playlist parent re-runs its children.
    """
    return await runs.retranslate(request_id, body)


@router.get(
    "/requests/{request_id}/tracks/{track_number}/lyrics",
    response_model=TrackLyricsPreviewResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def get_track_lyrics(
    request_id: str,
    track_number: int,
    telegram_user_id: int = Query(...),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
    max_lines: int = Depends(get_lyrics_preview_max_lines),
) -> TrackLyricsPreviewResponse:
    """Return the current lyrics content of one track as a capped preview.

    The track is addressed by its human-facing ``track_number`` — the very
    identifier the retry endpoint takes — so a consumer needs no prior
    album-detail fetch and never resolves an internal ``track_id``. The
    content is whatever the pipeline wrote last (translation or original),
    truncated to ``LYRICS_PREVIEW_MAX_LINES`` non-empty lines. Nothing is
    cached and no state changes. Only the request's owner may read it
    (``403`` otherwise).
    """
    async with session_factory() as session:
        row = await repository.get_request(session, request_id)
        if row is None:
            raise ProblemError(
                status.HTTP_404_NOT_FOUND,
                Problem.REQUEST_NOT_FOUND,
                "Request not found",
            )
        ensure_owner(row, telegram_user_id)
        track = await repository.get_track_by_number(session, request_id, track_number)
        if track is None:
            raise ProblemError(
                status.HTTP_404_NOT_FOUND, Problem.TRACK_NOT_FOUND, "Track not found"
            )
        preview = await asyncio.to_thread(
            read_lyrics_preview, track.lyrics_file_path, max_lines
        )
        if preview is None:
            raise ProblemError(
                status.HTTP_404_NOT_FOUND,
                Problem.LYRICS_NOT_FOUND,
                "No lyrics file for this track",
            )
        content, truncated = preview
        return TrackLyricsPreviewResponse(
            track_id=track.id,
            track_number=track.track_number,
            title=track.title,
            lyrics_status=track.lyrics_status or LYRICS_PENDING,
            lyrics_kind=track.lyrics_kind,
            source_language=track.source_language,
            lyrics_file_path=track.lyrics_file_path,
            content=content,
            content_truncated=truncated,
        )


@router.post(
    "/requests/{request_id}/tracks/{track_number}/retry-lyrics",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RetryLyricsResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def retry_track_lyrics(
    request_id: str,
    track_number: int,
    body: RetranslateRequest,
    runs: LyricsRuns = Depends(),
) -> RetryLyricsResponse:
    """Re-run the lyrics pipeline for ONE track and leave the rest untouched."""
    return await runs.retry_track(request_id, track_number, body)
