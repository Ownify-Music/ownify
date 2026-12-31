"""Repeating a failed request, from the bot and from the Mini App.

``POST /requests/{id}/retry`` and ``POST /tma/requests/{id}/retry`` do the
same: with files in the library the lyrics run again on the same request,
otherwise a new request starts from the same input
(:mod:`app.pipeline.retry`).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.limits import Limits
from app.access.owners import ensure_owner
from app.api.deps import (
    enforce_rate_limit,
    get_limits,
    get_rate_limiter,
    get_retry_handlers,
    get_session_factory,
    request_turn,
    verify_internal_token,
    verify_tma_user,
)
from app.api.lyrics_schemas import RetranslateRequest
from app.api.request_schemas import RequestResponse, RetryRequest
from app.api.v1.request_lyrics import LyricsRuns
from app.core.problems import Problem, ProblemError
from app.core.rate_limiter import RateLimiter
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.statuses import STATUS_QUEUED
from app.extensions.registry import RetryCard, RetryHandler
from app.pipeline.retry import (
    AlreadyRepeatedError,
    can_retry,
    repeat,
    requests_with_files,
)

router = APIRouter()


class Retrier:
    """The services a retry needs, collected by FastAPI."""

    def __init__(
        self,
        request: Request,
        session_factory: async_sessionmaker[AsyncSession] = Depends(
            get_session_factory
        ),
        handlers: dict[str, RetryHandler] = Depends(get_retry_handlers),
        runs: LyricsRuns = Depends(),
        rate_limiter: RateLimiter | None = Depends(get_rate_limiter),
        limits: Limits | None = Depends(get_limits),
    ) -> None:
        self._state: Any = request.app.state
        self._session_factory = session_factory
        self._handlers = handlers
        self._rate_limiter = rate_limiter
        self._runs = runs
        self._limits = limits

    async def retry(
        self, request_id: str, telegram_user_id: int, card: RetryCard
    ) -> RequestResponse:
        """Repeat the user's failed request; the answer names what runs now."""
        enforce_rate_limit(self._rate_limiter, "request", telegram_user_id)
        async with self._session_factory() as session:
            row = await repository.get_request(session, request_id)
            if row is None:
                raise ProblemError(
                    status.HTTP_404_NOT_FOUND,
                    Problem.REQUEST_NOT_FOUND,
                    "Request not found",
                )
            ensure_owner(row, telegram_user_id)
            has_files = row.id in await requests_with_files(session, [row])
        if not can_retry(row, has_files=has_files, retry_types=self._handlers):
            raise ProblemError(
                status.HTTP_409_CONFLICT,
                Problem.NOT_RETRYABLE,
                "Only a failed request can be repeated",
            )
        if has_files:
            return await self._run_lyrics(request_id, telegram_user_id, card)
        async with request_turn(self._limits, telegram_user_id):
            try:
                new_id = await repeat(
                    self._state, self._session_factory, self._handlers, row, card
                )
            except AlreadyRepeatedError as error:
                raise ProblemError(
                    status.HTTP_409_CONFLICT,
                    Problem.ALREADY_RUNNING,
                    f"The same request is under way: {error.request_id}",
                    params={"what": "request"},
                ) from None
        return RequestResponse(request_id=new_id, status=STATUS_QUEUED)

    async def _run_lyrics(
        self, request_id: str, telegram_user_id: int, card: RetryCard
    ) -> RequestResponse:
        """The card moves with the accepted run: a refusal leaves it alone."""
        shown = (
            (card.telegram_chat_id, card.telegram_message_id)
            if card.telegram_chat_id and card.telegram_message_id
            else None
        )
        answer = await self._runs.retranslate(
            request_id, RetranslateRequest(telegram_user_id=telegram_user_id), shown
        )
        return RequestResponse(request_id=answer.request_id, status=answer.status)


@router.post(
    "/requests/{request_id}/retry",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RequestResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["requests"],
)
async def retry_request(
    request_id: str, body: RetryRequest, retrier: Retrier = Depends()
) -> RequestResponse:
    """Repeat a failed request; the card given shows the new one."""
    card = RetryCard(body.telegram_chat_id, body.telegram_message_id)
    return await retrier.retry(request_id, body.telegram_user_id, card)


@router.post(
    "/tma/requests/{request_id}/retry",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RequestResponse,
    tags=["tma"],
)
async def tma_retry_request(
    request_id: str,
    user: TmaUser = Depends(verify_tma_user),
    retrier: Retrier = Depends(),
) -> RequestResponse:
    """Repeat a failed request from the Mini App."""
    return await retrier.retry(request_id, user.id, RetryCard())
