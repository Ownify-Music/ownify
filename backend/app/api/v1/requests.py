"""REST endpoints for music requests: detail, history, card.

The lyrics endpoints of a request (retranslate, preview, retry) live in
:mod:`app.api.v1.request_lyrics`.
"""

from __future__ import annotations

import logging
from collections.abc import Collection

from fastapi import APIRouter, Depends, Query
from fastapi import status as http_status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.owners import ensure_owner
from app.api.deps import (
    get_request_views,
    get_retry_handlers,
    get_session_factory,
    verify_internal_token,
)
from app.api.request_schemas import (
    MAX_QUERY_LENGTH,
    RequestDetailResponse,
    RequestListItem,
    RequestListResponse,
    TelegramMessageUpdate,
    TelegramMessageUpdateResponse,
    TrackResponse,
)
from app.api.v1.request_detail import (
    LoadedFields,
    RequestView,
    load_view_fields,
    ordered_tracks,
    request_detail_fields,
    track_fields,
    view_fields,
)
from app.core.problems import Problem, ProblemError
from app.db import repository
from app.db.models import Request as RequestRow
from app.extensions.registry import RetryHandler
from app.library.history_search import HistoryStatus, find_history
from app.pipeline.retry import can_retry, requests_with_files

logger = logging.getLogger(__name__)

router = APIRouter(tags=["requests"])


@router.get(
    "/requests/{request_id}",
    response_model=RequestDetailResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def get_request(
    request_id: str,
    telegram_user_id: int = Query(...),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
    views: tuple[RequestView, ...] = Depends(get_request_views),
    retry_types: dict[str, RetryHandler] = Depends(get_retry_handlers),
) -> RequestDetailResponse:
    """Return one request with its tracks to its owner.

    ``404`` when the request does not exist, ``403`` when ``telegram_user_id``
    (the acting user) does not own it.
    """
    async with session_factory() as session:
        row = await repository.get_request_with_tracks(session, request_id)
        loaded = await load_view_fields(session, [row] if row else [], views)

    if row is None:
        raise ProblemError(
            http_status.HTTP_404_NOT_FOUND,
            Problem.REQUEST_NOT_FOUND,
            "Request not found",
        )
    ensure_owner(row, telegram_user_id)
    return _to_detail_response(row, views, retry_types, loaded)


@router.get(
    "/requests",
    response_model=RequestListResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def list_requests(
    telegram_user_id: int = Query(...),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    q: str | None = Query(default=None, max_length=MAX_QUERY_LENGTH),
    status: HistoryStatus | None = Query(default=None),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
    views: tuple[RequestView, ...] = Depends(get_request_views),
    retry_types: dict[str, RetryHandler] = Depends(get_retry_handlers),
) -> RequestListResponse:
    """A newest-first page of a user's requests, found by ``q`` and ``status``."""
    async with session_factory() as session:
        rows, total = await find_history(
            session,
            telegram_user_id,
            query=q,
            status=status,
            limit=limit,
            offset=offset,
        )
        with_files = await requests_with_files(session, rows)
        loaded = await load_view_fields(session, rows, views)

    return RequestListResponse(
        items=[
            RequestListItem(
                request_id=row.id,
                status=row.status,
                artist_name=row.artist_name,
                album_name=row.album_name,
                request_type=row.request_type,
                track_title=row.track_title,
                deleted_at=row.deleted_at,
                created_at=row.created_at,
                error_code=row.error_code,
                error_params=row.error_params,
                can_retry=can_retry(
                    row, has_files=row.id in with_files, retry_types=retry_types
                ),
                **view_fields(row, views, RequestListItem, loaded),
            )
            for row in rows
        ],
        total=total,
    )


@router.put(
    "/requests/{request_id}/telegram-message",
    response_model=TelegramMessageUpdateResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def update_telegram_message(
    request_id: str,
    payload: TelegramMessageUpdate,
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> TelegramMessageUpdateResponse:
    """Re-register the Living Status Card coordinates for a request.

    Called by the bot after an edit fallback sent a fresh card message; all
    subsequent notifications then edit the new card. Allowed from any state.
    """
    async with session_factory() as session:
        row = await repository.update_request_telegram_message(
            session,
            request_id,
            payload.telegram_chat_id,
            payload.telegram_message_id,
        )

    if row is None:
        raise ProblemError(
            http_status.HTTP_404_NOT_FOUND,
            Problem.REQUEST_NOT_FOUND,
            "Request not found",
        )

    logger.info(
        "updated telegram message coordinates: request=%s chat=%s message=%s",
        request_id,
        payload.telegram_chat_id,
        payload.telegram_message_id,
    )
    return TelegramMessageUpdateResponse(status="updated")


def _to_detail_response(
    row: RequestRow,
    views: tuple[RequestView, ...],
    retry_types: Collection[str],
    loaded: LoadedFields,
) -> RequestDetailResponse:
    """Map a request row plus its tracks onto the internal detail schema."""
    return RequestDetailResponse(
        **request_detail_fields(row, retry_types),
        **view_fields(row, views, RequestDetailResponse, loaded),
        tracks=[
            TrackResponse(
                **track_fields(track),
                file_path=track.file_path,
                lyrics_file_path=track.lyrics_file_path,
            )
            for track in ordered_tracks(row)
        ],
    )
