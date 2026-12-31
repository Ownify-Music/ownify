"""Repeating a failed request.

A terminal request is never reopened, so a retry is one of two things: a
request whose files reached the library runs its lyrics again; any other is
repeated from its stored input as a new request by the handler of its source
type (``ExtensionRegistry.add_retry_handler``). This module decides which of
them applies and runs the second.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Collection, Iterable, Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Request, Track
from app.db.statuses import STATUS_FAILED, TERMINAL_STATES
from app.extensions.registry import RetryCard, RetryHandler

logger = logging.getLogger(__name__)

# two taps at once must not repeat a request twice: the check for the same
# input under way and the new row belong together (one process per database)
_repeating = asyncio.Lock()


class AlreadyRepeatedError(Exception):
    """The same input is already under way in another request."""

    def __init__(self, request_id: str) -> None:
        super().__init__(request_id)
        self.request_id = request_id


def can_repeat(request: Request, retry_types: Collection[str]) -> bool:
    """Whether ``request`` can be asked again: somebody repeats its type, and
    it still knows what it was asked for."""
    return request.source_type in retry_types and bool(
        request.source_url or request.text_query
    )


def can_retry(
    request: Request, *, has_files: bool, retry_types: Collection[str]
) -> bool:
    """Whether ``request`` failed and can be repeated."""
    return request.status == STATUS_FAILED and (
        has_files or can_repeat(request, retry_types)
    )


async def requests_with_files(
    session: AsyncSession, requests: Iterable[Request]
) -> set[str]:
    """Ids of the failed ones among ``requests`` that have files in the library."""
    failed = [row.id for row in requests if row.status == STATUS_FAILED]
    if not failed:
        return set()
    rows = await session.scalars(
        select(Track.request_id)
        .where(Track.request_id.in_(failed), Track.file_path.is_not(None))
        .distinct()
    )
    return set(rows)


async def repeat(
    state: Any,
    session_factory: async_sessionmaker[AsyncSession],
    handlers: Mapping[str, RetryHandler],
    request: Request,
    card: RetryCard,
) -> str:
    """Start a new request from the input of ``request``; its id.

    Raises :class:`AlreadyRepeatedError` when the user has a request with the
    same input under way.
    """
    async with _repeating:
        async with session_factory() as session:
            running = await _same_input_under_way(
                session, request, card.telegram_user_id or request.telegram_user_id
            )
        if running is not None:
            raise AlreadyRepeatedError(running)
        new_id = await handlers[request.source_type](state, request, card)
    logger.info("request %s repeated as %s", request.id, new_id)
    return new_id


async def _same_input_under_way(
    session: AsyncSession, request: Request, telegram_user_id: int
) -> str | None:
    return await session.scalar(
        select(Request.id)
        .where(
            Request.telegram_user_id == telegram_user_id,
            Request.source_type == request.source_type,
            Request.source_url.is_not_distinct_from(request.source_url),
            Request.text_query.is_not_distinct_from(request.text_query),
            Request.status.not_in(sorted(TERMINAL_STATES)),
        )
        .limit(1)
    )
