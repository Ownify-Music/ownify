"""Audio backfill endpoints: library-wide backfill + per-request re-analysis.

Thin transport adapters: validate input → call the :class:`AudioService` →
return. All analysis orchestration lives in the audio domain; the routers
here only guard concurrency (409 when the named task is already running),
map missing rows onto 404, and spawn the background tasks ``audio:backfill``
and ``audio:{id}`` through the shared TaskManager.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.deps import (
    get_audio_service,
    get_session_factory,
    get_task_manager,
    verify_internal_token,
)
from app.api.track_schemas import (
    AnalyzeAudioResponse,
    AudioBackfillRequest,
    AudioBackfillResponse,
)
from app.audio.audio_service import AudioService
from app.core.problems import Problem, ProblemError
from app.core.task_manager import TaskManager, audio_task
from app.db import repository

logger = logging.getLogger(__name__)

router = APIRouter(tags=["audio"])

BACKFILL_TASK_NAME = "audio:backfill"


@router.post(
    "/audio/backfill",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=AudioBackfillResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def start_audio_backfill(
    payload: AudioBackfillRequest | None = None,
    task_manager: TaskManager | None = Depends(get_task_manager),
    audio_service: AudioService | None = Depends(get_audio_service),
) -> AudioBackfillResponse:
    """Schedule the library-wide audio backfill as the ``audio:backfill`` task.

    The pending tracks (no ``audio_analyzed_at``, or all of them with
    ``force``) are grouped by their request and processed sequentially, one
    album at a time. Idempotent: re-running skips already-analyzed tracks.
    """
    body = payload if payload is not None else AudioBackfillRequest()

    if task_manager is not None and task_manager.is_running(BACKFILL_TASK_NAME):
        raise ProblemError(
            status.HTTP_409_CONFLICT,
            Problem.ALREADY_RUNNING,
            "Audio backfill already running",
            params={"what": "audio"},
        )
    if audio_service is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "Audio service is not wired",
        )

    request_ids = await audio_service.plan_backfill(body.force)

    if task_manager is None:
        logger.warning("would schedule audio backfill (task manager not wired)")
    else:
        await task_manager.spawn(
            BACKFILL_TASK_NAME, audio_service.run_backfill(request_ids)
        )

    logger.info(
        "audio backfill accepted: force=%s groups=%d", body.force, len(request_ids)
    )
    return AudioBackfillResponse(queued=len(request_ids))


@router.post(
    "/requests/{request_id}/analyze-audio",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=AnalyzeAudioResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def analyze_request_audio(
    request_id: str,
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
    task_manager: TaskManager | None = Depends(get_task_manager),
    audio_service: AudioService | None = Depends(get_audio_service),
) -> AnalyzeAudioResponse:
    """Re-run the audio polish pipeline for one request (force semantics).

    Resets ``audio_analyzed_at`` on the request's file-backed tracks and
    spawns ``audio:{request_id}`` — the pipeline then re-analyzes and
    re-tags every track.
    """
    if audio_service is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "Audio service is not wired",
        )

    async with session_factory() as session:
        row = await repository.get_request(session, request_id)
        if row is None:
            raise ProblemError(
                status.HTTP_404_NOT_FOUND,
                Problem.REQUEST_NOT_FOUND,
                "Request not found",
            )
        if task_manager is not None and task_manager.is_running(audio_task(request_id)):
            raise ProblemError(
                status.HTTP_409_CONFLICT,
                Problem.ALREADY_RUNNING,
                "Audio analysis already running for this request",
                params={"what": "audio"},
            )
        tracks_queued = await repository.reset_tracks_audio_analysis(
            session, request_id
        )

    if task_manager is None:
        logger.warning(
            "would schedule audio analysis: request=%s (task manager not wired)",
            request_id,
        )
    else:
        await task_manager.spawn(
            audio_task(request_id), audio_service.process_album_audio(request_id)
        )

    logger.info(
        "audio analysis accepted: request=%s tracks_queued=%d",
        request_id,
        tracks_queued,
    )
    return AnalyzeAudioResponse(request_id=request_id, tracks_queued=tracks_queued)
