"""What open databases know about an artist: the bot's card, the Mini App page."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.owners import ensure_owner
from app.api.deps import (
    get_artist_service,
    get_navidrome_client,
    get_session_factory,
    get_user_settings_service,
    verify_internal_token,
    verify_tma_user,
)
from app.api.library_schemas import ArtistProfileResponse
from app.artists.identity import is_mbid, is_real_artist
from app.artists.profile import ArtistQuery, ArtistService
from app.core.errors import ExternalServiceError
from app.core.navidrome_client import NavidromeClient
from app.core.problems import Problem, ProblemError, navidrome_unavailable
from app.core.tma_auth import TmaUser
from app.db import repository
from app.user_settings.service import UserSettingsService

router = APIRouter(tags=["artists"])


@router.get(
    "/artists",
    response_model=ArtistProfileResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def artist_profile(
    telegram_user_id: int = Query(...),
    name: str | None = Query(default=None, max_length=300),
    mbid: str | None = Query(default=None),
    request_id: str | None = Query(default=None),
    service: ArtistService = Depends(get_artist_service),
    user_settings: UserSettingsService = Depends(get_user_settings_service),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> ArtistProfileResponse:
    """The artist of a name, a MusicBrainz id or one of the user's requests."""
    query = await find_artist(
        service,
        session_factory,
        telegram_user_id,
        name=name,
        mbid=mbid,
        request_id=request_id,
    )
    locale = await user_settings.locale_of(telegram_user_id)
    return ArtistProfileResponse(**await service.profile(query, locale))


@router.get("/tma/artists/{artist_id}/about", response_model=ArtistProfileResponse)
async def tma_artist_about(
    artist_id: str,
    user: TmaUser = Depends(verify_tma_user),
    navidrome: NavidromeClient = Depends(get_navidrome_client),
    service: ArtistService = Depends(get_artist_service),
    user_settings: UserSettingsService = Depends(get_user_settings_service),
) -> ArtistProfileResponse:
    """What is known about an artist of the library."""
    try:
        artist = await navidrome.get_artist(artist_id)
    except ExternalServiceError:
        raise navidrome_unavailable() from None
    query = service.by_library_artist({"id": artist_id, **artist})
    locale = await user_settings.locale_of(user.id)
    return ArtistProfileResponse(**await service.profile(query, locale))


async def find_artist(
    service: ArtistService,
    session_factory: async_sessionmaker[AsyncSession],
    telegram_user_id: int,
    *,
    name: str | None = None,
    mbid: str | None = None,
    request_id: str | None = None,
) -> ArtistQuery:
    """Whom a client means by one of the three; ``404`` for nobody."""
    if request_id:
        return await _of_request(service, session_factory, request_id, telegram_user_id)
    if mbid and is_mbid(mbid):
        return await service.by_mbid(mbid.lower())
    if name and is_real_artist(name):
        return await service.by_name(name.strip())
    raise artist_not_found()


async def _of_request(
    service: ArtistService,
    session_factory: async_sessionmaker[AsyncSession],
    request_id: str,
    telegram_user_id: int,
) -> ArtistQuery:
    async with session_factory() as session:
        row = await repository.get_request(session, request_id)
    if row is None:
        raise ProblemError(
            status.HTTP_404_NOT_FOUND, Problem.REQUEST_NOT_FOUND, "Request not found"
        )
    ensure_owner(row, telegram_user_id)
    if not row.artist_name or not is_real_artist(row.artist_name):
        raise artist_not_found()
    return await service.by_name(row.artist_name, row.album_name)


def artist_not_found() -> ProblemError:
    return ProblemError(
        status.HTTP_404_NOT_FOUND, Problem.ARTIST_NOT_FOUND, "Artist not found"
    )
