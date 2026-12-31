"""Mini App actions on the lyrics of a request: all its tracks, or one.

The same operations as the bot's, authenticated by initData and
ownership-checked: ``retranslate`` runs again what has no translation yet
(with ``force`` everything) with an optional one-off language,
``retry-lyrics`` does it for a single track.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.deps import enforce_rate_limit, get_rate_limiter, verify_tma_user
from app.api.lyrics_schemas import (
    RetranslateRequest,
    RetranslateResponse,
    RetryLyricsResponse,
    TmaRetranslateRequest,
)
from app.api.v1.request_lyrics import LyricsRuns
from app.core.rate_limiter import RateLimiter
from app.core.tma_auth import TmaUser

router = APIRouter(tags=["tma"])


def _as_internal(user: TmaUser, body: TmaRetranslateRequest) -> RetranslateRequest:
    return RetranslateRequest(
        telegram_user_id=user.id,
        target_language=body.language,
        force=body.force,
        tracks=body.tracks,
        replace_edited=body.replace_edited,
    )


@router.post(
    "/tma/requests/{request_id}/retranslate",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RetranslateResponse,
)
async def tma_retranslate(
    request_id: str,
    body: TmaRetranslateRequest,
    user: TmaUser = Depends(verify_tma_user),
    rate_limiter: RateLimiter | None = Depends(get_rate_limiter),
    runs: LyricsRuns = Depends(),
) -> RetranslateResponse:
    """Selective retranslate from the Mini App (it may spend LLM calls)."""
    enforce_rate_limit(rate_limiter, "request", user.id)
    return await runs.retranslate(request_id, _as_internal(user, body))


@router.post(
    "/tma/requests/{request_id}/tracks/{track_number}/retry-lyrics",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RetryLyricsResponse,
)
async def tma_retry_track_lyrics(
    request_id: str,
    track_number: int,
    body: TmaRetranslateRequest,
    user: TmaUser = Depends(verify_tma_user),
    rate_limiter: RateLimiter | None = Depends(get_rate_limiter),
    runs: LyricsRuns = Depends(),
) -> RetryLyricsResponse:
    """Run the lyrics of one track again."""
    enforce_rate_limit(rate_limiter, "request", user.id)
    return await runs.retry_track(request_id, track_number, _as_internal(user, body))
