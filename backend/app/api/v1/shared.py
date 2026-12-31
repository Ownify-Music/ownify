"""Shared links: what one leads to, and asking for its release once more."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.limits import Limits
from app.api.deps import (
    enforce_rate_limit,
    get_library_service,
    get_limits,
    get_rate_limiter,
    get_retry_handlers,
    get_session_factory,
    request_turn,
    verify_internal_token,
)
from app.api.people_schemas import SharedView
from app.api.request_schemas import RequestResponse, RetryRequest
from app.core.errors import ExternalServiceError
from app.core.problems import Problem, ProblemError, navidrome_unavailable
from app.core.rate_limiter import RateLimiter
from app.db.statuses import STATUS_QUEUED
from app.extensions.registry import RetryCard, RetryHandler
from app.library.service import LibraryService
from app.library.sharing import Shared, Sharing
from app.pipeline.retry import AlreadyRepeatedError, repeat

router = APIRouter(
    prefix="/shared", tags=["library"], dependencies=[Depends(verify_internal_token)]
)


class SharedLinks:
    """Follows a payload, or refuses it."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession] = Depends(
            get_session_factory
        ),
        library: LibraryService = Depends(get_library_service),
        handlers: dict[str, RetryHandler] = Depends(get_retry_handlers),
    ) -> None:
        self.session_factory = session_factory
        self.handlers = handlers
        self._sharing = Sharing(session_factory, library)

    async def follow(self, payload: str) -> Shared:
        try:
            shared = await self._sharing.find(payload)
        except ExternalServiceError:
            raise navidrome_unavailable() from None
        if shared is None:
            raise ProblemError(
                status.HTTP_404_NOT_FOUND,
                Problem.NOTHING_SHARED,
                "This link leads nowhere",
            )
        return shared

    def can_request(self, shared: Shared) -> bool:
        """Whether its files are gone and an extension can bring them again."""
        return (
            shared.album_id is None
            and shared.request is not None
            and shared.request.source_type in self.handlers
        )


@router.get("/{payload}", response_model=SharedView)
async def read_shared(payload: str, links: SharedLinks = Depends()) -> SharedView:
    """The release a shared link leads to."""
    shared = await links.follow(payload)
    return SharedView(
        artist_name=shared.artist_name,
        album_name=shared.album_name,
        track_title=shared.track_title,
        quality=shared.quality,
        album_id=shared.album_id,
        can_request=links.can_request(shared),
    )


@router.post(
    "/{payload}/request",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RequestResponse,
)
async def request_shared(
    payload: str,
    body: RetryRequest,
    request: Request,
    links: SharedLinks = Depends(),
    rate_limiter: RateLimiter | None = Depends(get_rate_limiter),
    limits: Limits | None = Depends(get_limits),
) -> RequestResponse:
    """Ask for a shared release whose files are gone, as a request of one's own."""
    enforce_rate_limit(rate_limiter, "request", body.telegram_user_id)
    shared = await links.follow(payload)
    original: Any = shared.request
    if not links.can_request(shared):
        raise ProblemError(
            status.HTTP_409_CONFLICT,
            Problem.NOT_RETRYABLE,
            "This release cannot be requested again",
        )
    async with request_turn(limits, body.telegram_user_id):
        card = RetryCard(
            body.telegram_chat_id, body.telegram_message_id, body.telegram_user_id
        )
        try:
            new_id = await repeat(
                request.app.state, links.session_factory, links.handlers, original, card
            )
        except AlreadyRepeatedError as error:
            raise ProblemError(
                status.HTTP_409_CONFLICT,
                Problem.ALREADY_RUNNING,
                f"The same request is under way: {error.request_id}",
                params={"what": "request"},
            ) from None
    return RequestResponse(request_id=new_id, status=STATUS_QUEUED)
