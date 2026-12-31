"""TMA API router — the Mini App's backend surface.

NO ``X-Internal-Token`` on ``/tma/*`` routes: Telegram initData IS the auth.
Every endpoint except cover-art depends on
:func:`verify_tma_user`, which validates the ``X-Telegram-Init-Data`` header
(HMAC-SHA256 + freshness + allowlist) and injects the validated
:class:`TmaUser`. These are the ONLY ``/api/`` routes exposed through the
public gateway.

Thin transport adapters: validate input → call a domain service or the
repository → return. Catalog reads go through :class:`LibraryService`;
queue/history/detail reads go through the shared repository.

The cover-art proxy is the deliberate auth exception: the Mini App renders
artwork via ``<img>`` tags, which cannot carry custom headers. It serves
ONLY image bytes — no user data — and is reachable only under
``/api/v1/tma/`` through the gateway.
"""

from __future__ import annotations

import logging
from collections.abc import Collection
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi import status as http_status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.people import People
from app.api.deps import (
    get_active_statuses,
    get_library_lookup,
    get_library_service,
    get_people,
    get_progress_reporter,
    get_request_views,
    get_retry_handlers,
    get_session_factory,
    get_user_settings_service,
    get_waiting_statuses,
    get_weekly_album_service,
    verify_tma_user,
)
from app.api.library_schemas import (
    GenreResponse,
    TmaAlbumDetailResponse,
    TmaAlbumResponse,
    TmaAlbumSongResponse,
    TmaAlbumsResponse,
    TmaArtistDetailResponse,
    TmaArtistResponse,
    TmaArtistsResponse,
    TmaGenresResponse,
    TmaSearchLibraryResponse,
    TmaSearchSongResponse,
    TmaWeeklyAlbumResponse,
)
from app.api.request_schemas import (
    MAX_QUERY_LENGTH,
    TmaHistoryItem,
    TmaHistoryResponse,
    TmaQueueItem,
    TmaQueueResponse,
    TmaRequestDetailResponse,
    TmaTrackResponse,
)
from app.api.user_schemas import (
    TmaExtensionsResponse,
    TmaLibraryStats,
    TmaMeResponse,
    TmaUserResponse,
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
from app.audio.cover_embedder import image_type
from app.config import get_settings
from app.core.errors import ExternalServiceError, OwnifyError
from app.core.problems import Problem, ProblemError, navidrome_unavailable
from app.core.tg_notifier import card_track_title
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.models import Request as RequestRow
from app.db.statuses import (
    COMPLETED_STATES,
    STATUS_IMPORTED,
    STATUS_PROCESSING_LYRICS,
)
from app.extensions.registry import RetryHandler
from app.library.album_quality import LibraryEntry, QualityClass
from app.library.history_search import HistoryStatus, find_history
from app.library.lookup import LibraryLookup
from app.library.service import LibraryService
from app.library.weekly_album import WeeklyAlbumService
from app.pipeline.retry import can_retry, requests_with_files
from app.remote.protocol import LookupAnswer, LookupRequest
from app.user_settings.service import UserSettingsService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["tma"])

_COVER_ART_CACHE_HEADER = "private, max-age=86400"


def _library_http_error(error: OwnifyError) -> ProblemError:
    """Map a library-domain error onto its HTTP status (422 / 502)."""
    if isinstance(error, ExternalServiceError):
        return navidrome_unavailable()
    return ProblemError(
        http_status.HTTP_422_UNPROCESSABLE_CONTENT,
        Problem.INVALID_REQUEST,
        error.message,
    )


def _cover_art_http_error(error: OwnifyError) -> ProblemError:
    """Map a cover-art failure onto 404 (unknown id) / 422 / 502."""
    if isinstance(error, ExternalServiceError):
        details = error.details if isinstance(error.details, dict) else {}
        if details.get("status_code") == http_status.HTTP_404_NOT_FOUND:
            return ProblemError(
                http_status.HTTP_404_NOT_FOUND,
                Problem.LIBRARY_ITEM_NOT_FOUND,
                "Cover art not found",
            )
        return navidrome_unavailable()
    return ProblemError(
        http_status.HTTP_422_UNPROCESSABLE_CONTENT,
        Problem.INVALID_REQUEST,
        error.message,
    )


def _image_content_type(data: bytes) -> str:
    """Sniff the image media type from magic bytes (upstream-equivalent)."""
    if embeddable := image_type(data):
        return embeddable
    if data.startswith(b"GIF8"):
        return "image/gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


async def _fetch_library_stats(service: LibraryService) -> TmaLibraryStats | None:
    """Sum library counters using LibraryService; ``None`` when unreachable."""
    try:
        stats = await service.get_stats()
        return TmaLibraryStats(**stats)
    except Exception as error:
        logger.warning(
            "tma/me: navidrome unreachable — library stats omitted: %s", error
        )
        return None


@router.get("/tma/me", response_model=TmaMeResponse)
async def tma_me(
    request: Request,
    user: TmaUser = Depends(verify_tma_user),
    service: LibraryService = Depends(get_library_service),
    user_settings: UserSettingsService = Depends(get_user_settings_service),
    people: People = Depends(get_people),
) -> TmaMeResponse:
    """The validated user, their interface language and the library summary."""
    name = " ".join(filter(None, (user.first_name, user.last_name)))
    await people.remember(user.id, name, user.username)
    storage = getattr(request.app.state, "storage", None)
    return TmaMeResponse(
        user=TmaUserResponse(**asdict(user)),
        library=await _fetch_library_stats(service),
        locale=await user_settings.report_language(user.id, user.language_code),
        dev_mode=get_settings().tma_dev_mode,
        version=request.app.version,
        disk_low=storage is not None and storage.is_low(),
        is_admin=people.is_admin(user.id),
        bot_username=people.bot_username,
        several_people=len(people.everyone()) > 1,
    )


@router.get(
    "/tma/extensions",
    response_model=TmaExtensionsResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_extensions(
    request: Request,
) -> TmaExtensionsResponse:
    """The extensions that run here; the Mini App shows only their parts."""
    extensions = getattr(request.app.state, "extensions", None)
    remote = getattr(request.app.state, "remote_directory", None)
    names = [
        *(extensions.names if extensions else ()),
        *(remote.names if remote else ()),
    ]
    return TmaExtensionsResponse(
        enabled=list(dict.fromkeys(names)),
        operations=[
            f"{operation.method.upper()} {operation.path.removeprefix('/api/v1')}"
            for operation in (extensions.client_operations if extensions else ())
        ],
    )


@router.get(
    "/tma/artists",
    response_model=TmaArtistsResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_artists(
    library: LibraryService = Depends(get_library_service),
) -> TmaArtistsResponse:
    """Return the flattened artists index (A–Z order from Subsonic)."""
    try:
        artists = await library.list_artists()
    except OwnifyError as error:
        raise _library_http_error(error) from None
    return TmaArtistsResponse(
        items=[TmaArtistResponse(**artist) for artist in artists],
        total=len(artists),
    )


@router.get(
    "/tma/artists/{artist_id}",
    response_model=TmaArtistDetailResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_artist_detail(
    artist_id: str,
    library: LibraryService = Depends(get_library_service),
) -> TmaArtistDetailResponse:
    """Return one artist with their albums."""
    try:
        detail = await library.get_artist(artist_id)
    except OwnifyError as error:
        raise _library_http_error(error) from None
    return TmaArtistDetailResponse(
        **{key: value for key, value in detail.items() if key != "albums"},
        albums=[TmaAlbumResponse(**album) for album in detail["albums"]],
    )


@router.get(
    "/tma/albums",
    response_model=TmaAlbumsResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_albums(
    type: str = Query(default="newest"),
    size: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    quality: QualityClass | None = Query(default=None),
    genre: str | None = Query(default=None, max_length=200),
    library: LibraryService = Depends(get_library_service),
) -> TmaAlbumsResponse:
    """One page of the album list, of one quality class when asked for.

    With ``genre`` the albums of that genre by name; ``type`` is not used.
    """
    try:
        albums = await library.list_albums(type, size, offset, quality, genre)
    except OwnifyError as error:
        raise _library_http_error(error) from None
    return TmaAlbumsResponse(
        items=[TmaAlbumResponse(**album) for album in albums],
        offset=offset,
        size=size,
    )


@router.get(
    "/tma/genres",
    response_model=TmaGenresResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_genres(
    library: LibraryService = Depends(get_library_service),
) -> TmaGenresResponse:
    """The genres of the files, for the filter of the album list."""
    try:
        genres = await library.list_genres()
    except OwnifyError as error:
        raise _library_http_error(error) from None
    return TmaGenresResponse(items=[GenreResponse(**genre) for genre in genres])


@router.get(
    "/tma/weekly-album",
    response_model=TmaWeeklyAlbumResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_weekly_album(
    service: WeeklyAlbumService = Depends(get_weekly_album_service),
) -> TmaWeeklyAlbumResponse:
    """The album of the week, for the home page."""
    try:
        album = await service.current()
    except OwnifyError as error:
        raise _library_http_error(error) from None
    if album is None:
        return TmaWeeklyAlbumResponse()
    fields = {key: album[key] for key in TmaAlbumResponse.model_fields if key in album}
    return TmaWeeklyAlbumResponse(album=TmaAlbumResponse(**fields))


@router.get("/tma/albums/{album_id}", response_model=TmaAlbumDetailResponse)
async def tma_album_detail(
    album_id: str,
    user: TmaUser = Depends(verify_tma_user),
    library: LibraryService = Depends(get_library_service),
) -> TmaAlbumDetailResponse:
    """One album with its songs, their formats and the state of their lyrics."""
    try:
        detail = await library.get_album(album_id, user.id)
    except OwnifyError as error:
        raise _library_http_error(error) from None
    return TmaAlbumDetailResponse(
        **{key: value for key, value in detail.items() if key != "songs"},
        songs=[TmaAlbumSongResponse(**song) for song in detail["songs"]],
    )


@router.get("/tma/cover-art")
async def tma_cover_art(
    art_id: str = Query(..., alias="id", min_length=1),
    size: int | None = Query(default=None, ge=1),
    library: LibraryService = Depends(get_library_service),
) -> Response:
    """Proxy Subsonic ``getCoverArt`` bytes with a private cache header.

    No initData required (the ``<img>``-tag exception); the response carries
    ``Cache-Control: private, max-age=86400`` so browsers reuse artwork
    without re-hitting the backend.
    """
    try:
        data = await library.get_cover_art(art_id, size)
    except OwnifyError as error:
        raise _cover_art_http_error(error) from None
    return Response(
        content=data,
        media_type=_image_content_type(data),
        headers={"Cache-Control": _COVER_ART_CACHE_HEADER},
    )


@router.get(
    "/tma/search-library",
    response_model=TmaSearchLibraryResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_search_library(
    q: str = Query(..., min_length=1, max_length=MAX_QUERY_LENGTH),
    library: LibraryService = Depends(get_library_service),
) -> TmaSearchLibraryResponse:
    """Search the owned library: artists, albums, and songs."""
    try:
        results = await library.search_library(q)
    except OwnifyError as error:
        raise _library_http_error(error) from None
    return TmaSearchLibraryResponse(
        artists=[TmaArtistResponse(**artist) for artist in results["artists"]],
        albums=[TmaAlbumResponse(**album) for album in results["albums"]],
        songs=[TmaSearchSongResponse(**song) for song in results["songs"]],
    )


@router.post(
    "/tma/library/lookup",
    response_model=LookupAnswer,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_library_lookup(
    body: LookupRequest,
    lookup: LibraryLookup = Depends(get_library_lookup),
) -> LookupAnswer:
    """For every track the album of the library that has it, or ``null``."""
    try:
        found = await lookup.find([(item.artist, item.title) for item in body.tracks])
    except OwnifyError as error:
        raise _library_http_error(error) from None
    return LookupAnswer(found=found)


# ─── Queue / history / detail / creation / catalog search ────────────────────


def _to_queue_item(
    row: RequestRow,
    reporter: Any | None,
    views: tuple[RequestView, ...],
    cover_art_id: str | None,
    loaded: LoadedFields,
) -> TmaQueueItem:
    """Map a request row plus the reporter's percent onto a queue item."""
    percent = reporter.get_last_percent(row.id) if reporter is not None else None
    return TmaQueueItem(
        request_id=row.id,
        status=row.status,
        artist_name=row.artist_name,
        album_name=row.album_name,
        request_type=row.request_type or "album",
        track_title=card_track_title(row),
        percent=percent,
        created_at=row.created_at,
        error=row.error,
        error_code=row.error_code,
        error_params=row.error_params,
        cover_art_id=cover_art_id,
        **view_fields(row, views, TmaQueueItem, loaded),
    )


def _to_history_item(
    row: RequestRow,
    views: tuple[RequestView, ...],
    *,
    retryable: bool,
    cover_art_id: str | None,
    loaded: LoadedFields,
) -> TmaHistoryItem:
    """Map a request row onto a history item (no percent)."""
    return TmaHistoryItem(
        request_id=row.id,
        status=row.status,
        artist_name=row.artist_name,
        album_name=row.album_name,
        request_type=row.request_type or "album",
        track_title=card_track_title(row),
        deleted_at=row.deleted_at,
        created_at=row.created_at,
        error_code=row.error_code,
        error_params=row.error_params,
        can_retry=retryable,
        cover_art_id=cover_art_id,
        **view_fields(row, views, TmaHistoryItem, loaded),
    )


def _to_detail_response(
    row: RequestRow,
    views: tuple[RequestView, ...],
    retry_types: Collection[str],
    album: LibraryEntry,
    loaded: LoadedFields,
) -> TmaRequestDetailResponse:
    """Map a request row onto the TMA detail schema (no filesystem paths)."""
    return TmaRequestDetailResponse(
        **request_detail_fields(row, retry_types),
        **view_fields(row, views, TmaRequestDetailResponse, loaded),
        album_id=album.id,
        cover_art_id=album.cover_art_id,
        tracks=[
            TmaTrackResponse(**track_fields(track)) for track in ordered_tracks(row)
        ],
    )


# the statuses in which the request's files are in the library
_IMPORTED = COMPLETED_STATES | {STATUS_IMPORTED, STATUS_PROCESSING_LYRICS}


async def _album_of(row: RequestRow, library: LibraryService) -> LibraryEntry:
    """The album the request produced; an empty entry before the import."""
    found = None
    if row.status in _IMPORTED:
        found = await library.find_album(row.artist_name, row.album_name)
    return found or LibraryEntry(None, None)


@router.get("/tma/queue", response_model=TmaQueueResponse)
async def tma_queue(
    user: TmaUser = Depends(verify_tma_user),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
    reporter: Any | None = Depends(get_progress_reporter),
    active: tuple[str, ...] = Depends(get_active_statuses),
    waiting: tuple[str, ...] = Depends(get_waiting_statuses),
    views: tuple[RequestView, ...] = Depends(get_request_views),
    library: LibraryService = Depends(get_library_service),
) -> TmaQueueResponse:
    """Return the user's non-terminal requests, newest first.

    A playlist that is under way stands for its parts, except those that wait
    for an answer.

    ``percent`` comes from the progress reporter's in-memory state —
    best-effort, ``null`` when unknown (resolving, or a restarted backend
    before the next sample).
    """
    async with session_factory() as session:
        rows = await repository.list_queue_requests(session, user.id, active, waiting)
        loaded = await load_view_fields(session, rows, views)
    return TmaQueueResponse(
        items=[
            _to_queue_item(
                row,
                reporter,
                views,
                (await _album_of(row, library)).cover_art_id,
                loaded,
            )
            for row in rows
        ]
    )


@router.get("/tma/history", response_model=TmaHistoryResponse)
async def tma_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    q: str | None = Query(default=None, max_length=MAX_QUERY_LENGTH),
    status: HistoryStatus | None = Query(default=None),
    user: TmaUser = Depends(verify_tma_user),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
    views: tuple[RequestView, ...] = Depends(get_request_views),
    retry_types: dict[str, RetryHandler] = Depends(get_retry_handlers),
    library: LibraryService = Depends(get_library_service),
) -> TmaHistoryResponse:
    """A newest-first page of the user's requests, found by ``q`` and ``status``."""
    async with session_factory() as session:
        rows, total = await find_history(
            session, user.id, query=q, status=status, limit=limit, offset=offset
        )
        with_files = await requests_with_files(session, rows)
        loaded = await load_view_fields(session, rows, views)
    items = [
        _to_history_item(
            row,
            views,
            retryable=can_retry(
                row, has_files=row.id in with_files, retry_types=retry_types
            ),
            cover_art_id=(await _album_of(row, library)).cover_art_id,
            loaded=loaded,
        )
        for row in rows
    ]
    return TmaHistoryResponse(items=items, total=total)


@router.get("/tma/requests/{request_id}", response_model=TmaRequestDetailResponse)
async def tma_request_detail(
    request_id: str,
    user: TmaUser = Depends(verify_tma_user),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
    views: tuple[RequestView, ...] = Depends(get_request_views),
    retry_types: dict[str, RetryHandler] = Depends(get_retry_handlers),
    library: LibraryService = Depends(get_library_service),
) -> TmaRequestDetailResponse:
    """Return the full request detail, ownership-checked."""
    async with session_factory() as session:
        row = await repository.get_request_with_tracks(session, request_id)
        loaded = await load_view_fields(session, [row] if row else [], views)

    if row is None:
        raise ProblemError(
            http_status.HTTP_404_NOT_FOUND,
            Problem.REQUEST_NOT_FOUND,
            "Request not found",
        )
    if row.telegram_user_id != user.id:
        raise ProblemError(
            http_status.HTTP_403_FORBIDDEN,
            Problem.NOT_OWNER,
            "Request belongs to another user",
        )
    album = await _album_of(row, library)
    return _to_detail_response(row, views, retry_types, album, loaded)
