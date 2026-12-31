"""Trimming: the Mini App by track, the bot by the request it asked about."""

from __future__ import annotations

import asyncio
import shutil
import tempfile
from collections.abc import Coroutine
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.api.deps import (
    get_track_page_service,
    get_trim_service,
    verify_internal_token,
    verify_tma_user,
)
from app.api.trim_schemas import (
    RequestTrimResult,
    SilentTracksResponse,
    TrimBody,
    TrimResult,
    WaveformResponse,
)
from app.api.v1.deletion import own_request
from app.api.v1.tracks import track_problem
from app.core.errors import OwnifyError
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser
from app.db.models import Track
from app.library.track_page import TrackPageService
from app.trim.service import TrimRefusedError, TrimService
from app.trim.silence import Span

router = APIRouter()

_REFUSALS = {
    TrimRefusedError.BUSY: (
        status.HTTP_409_CONFLICT,
        Problem.ALBUM_BUSY,
        "A request is still working on this file",
    ),
    TrimRefusedError.NOT_REGISTERED: (
        status.HTTP_409_CONFLICT,
        Problem.NOT_REGISTERED,
        "Ownify does not know the file, or cannot trim files of this type",
    ),
    TrimRefusedError.NOT_ALLOWED: (
        status.HTTP_403_FORBIDDEN,
        Problem.ADMIN_ONLY,
        "Somebody else requested this too: only an administrator may trim it",
    ),
    TrimRefusedError.INVALID_RANGE: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        Problem.INVALID_RANGE,
        "At least 5 seconds have to stay, and something has to go",
    ),
    TrimRefusedError.CHANGED: (
        status.HTTP_409_CONFLICT,
        Problem.TRACK_CHANGED,
        "The track is not what it was when this was chosen",
    ),
    TrimRefusedError.FAILED: (
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        Problem.TRIM_FAILED,
        "The file could not be read or cut; it is as it was",
    ),
}

# cuts go on when whoever asked is gone; the loop itself keeps no reference
_going_on: set[asyncio.Task[Any]] = set()


async def _answer(work: Coroutine[Any, Any, Any]) -> Any:
    """Finish the work even without a listener; refusals become problems."""
    task = asyncio.create_task(work)
    _going_on.add(task)
    task.add_done_callback(_going_on.discard)
    try:
        return await asyncio.shield(task)
    except TrimRefusedError as refusal:
        raise ProblemError(*_REFUSALS[refusal.reason]) from None


async def row_of_song(
    song_id: str,
    _: TmaUser = Depends(verify_tma_user),
    pages: TrackPageService = Depends(get_track_page_service),
) -> Track | None:
    try:
        return (await pages.find(song_id)).row
    except OwnifyError as error:
        raise track_problem(error) from None


@router.get(
    "/tma/tracks/{song_id}/waveform", response_model=WaveformResponse, tags=["tma"]
)
async def tma_waveform(
    row: Track | None = Depends(row_of_song),
    trims: TrimService = Depends(get_trim_service),
) -> WaveformResponse:
    """The track to choose a part of."""
    found = await _answer(trims.waveform(row))
    return WaveformResponse(duration_ms=found.duration_ms, peaks=found.peaks)


@router.get("/tma/tracks/{song_id}/listen", response_class=FileResponse, tags=["tma"])
async def tma_listen(
    instrumental: bool = False,
    row: Track | None = Depends(row_of_song),
    trims: TrimService = Depends(get_trim_service),
) -> FileResponse:
    """A small MP3 of the whole track or of its copy without the voice."""
    folder = Path(await asyncio.to_thread(tempfile.mkdtemp, prefix="ownify-listen-"))
    target = folder / "listen.mp3"
    try:
        await trims.listening_copy(row, target, instrumental=instrumental)
    except TrimRefusedError as refusal:
        shutil.rmtree(folder, ignore_errors=True)
        raise ProblemError(*_REFUSALS[refusal.reason]) from None
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return FileResponse(
        target,
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-store"},
        background=BackgroundTask(shutil.rmtree, folder, ignore_errors=True),
    )


@router.post("/tma/tracks/{song_id}/trim", response_model=TrimResult, tags=["tma"])
async def tma_trim(
    body: TrimBody,
    row: Track | None = Depends(row_of_song),
    user: TmaUser = Depends(verify_tma_user),
    trims: TrimService = Depends(get_trim_service),
) -> TrimResult:
    """Keep the chosen part of a track; the rest is gone for good."""
    span = Span(body.start_ms, body.end_ms)
    done = await _answer(trims.trim(row, span, body.duration_ms, user.id))
    return TrimResult(**done._asdict())


@router.get("/tma/silence", response_model=SilentTracksResponse, tags=["tma"])
async def tma_silent_tracks(
    user: TmaUser = Depends(verify_tma_user),
    trims: TrimService = Depends(get_trim_service),
) -> SilentTracksResponse:
    """Tracks with long silence the user may trim, the longest first."""
    items: list[Any] = await trims.silent_tracks(user.id)
    return SilentTracksResponse(items=items)


@router.post("/tma/silence/{track_id}", response_model=TrimResult, tags=["tma"])
async def tma_trim_silence(
    track_id: int,
    user: TmaUser = Depends(verify_tma_user),
    trims: TrimService = Depends(get_trim_service),
) -> TrimResult:
    """Cut the long silence off a track."""
    done = await _answer(trims.trim_silence(track_id, user.id))
    return TrimResult(**done._asdict())


@router.delete(
    "/tma/silence/{track_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tma"]
)
async def tma_keep_silence(
    track_id: int,
    user: TmaUser = Depends(verify_tma_user),
    trims: TrimService = Depends(get_trim_service),
) -> None:
    """Leave the silence of a track; it is not offered again."""
    await _answer(trims.keep_silence(track_id, user.id))


@router.post(
    "/requests/{request_id}/silence",
    response_model=RequestTrimResult,
    dependencies=[Depends(verify_internal_token)],
    tags=["requests"],
)
async def trim_request_silence(
    target: tuple[str, int] = Depends(own_request),
    trims: TrimService = Depends(get_trim_service),
) -> RequestTrimResult:
    """Cut the long silence off the tracks of a request (bot)."""
    return RequestTrimResult(**await _answer(trims.trim_request(*target)))


@router.delete(
    "/requests/{request_id}/silence",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_internal_token)],
    tags=["requests"],
)
async def keep_request_silence(
    target: tuple[str, int] = Depends(own_request),
    trims: TrimService = Depends(get_trim_service),
) -> None:
    """Leave the silence of a request's tracks (bot)."""
    await _answer(trims.keep_request(*target))
