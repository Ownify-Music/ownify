"""The page of one track of the library, addressed by its Navidrome id."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.deps import (
    get_active_statuses,
    get_library_lookup,
    get_library_service,
    get_lyrics_editor,
    get_session_factory,
    get_similar_tracks,
    get_singalong,
    get_track_page_service,
    get_trim_service,
    verify_tma_user,
)
from app.api.lyrics_schemas import LyricsLineEdit, TmaTrackLyricsResponse
from app.api.singalong_schemas import TrackSingalong
from app.api.track_schemas import (
    SimilarTrackItem,
    TmaSimilarTracksResponse,
    TmaTrackPageResponse,
)
from app.artists.similar_tracks import SimilarTracksService, TrackQuery
from app.core.errors import ExternalServiceError, OwnifyError
from app.core.navidrome_client import is_not_found
from app.core.problems import Problem, ProblemError, navidrome_unavailable
from app.core.tma_auth import TmaUser
from app.db import repository
from app.library.lookup import LibraryLookup, Pair, same_track
from app.library.service import LibraryService
from app.library.track_page import TrackPageService
from app.lyrics.lyrics_editor import LyricsEditError, LyricsEditor
from app.singalong.service import Singalong
from app.trim.service import TrimService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["tma"])

# what Subsonic answers for an id it does not know


@router.get("/tma/tracks/{song_id}", response_model=TmaTrackPageResponse)
async def tma_track(
    song_id: str,
    user: TmaUser = Depends(verify_tma_user),
    service: TrackPageService = Depends(get_track_page_service),
    trims: TrimService = Depends(get_trim_service),
    singalong: Singalong = Depends(get_singalong),
) -> TmaTrackPageResponse:
    """What is known about a track: its names, its sound, its lyrics' state."""
    try:
        found = await service.find(song_id, user.id)
        along = await singalong.offer(found.row, user.id)
        return TmaTrackPageResponse(
            **await service.describe(found),
            trim=await trims.offer(found.row, user.id),
            singalong=along and TrackSingalong(**along._asdict()),
        )
    except OwnifyError as error:
        raise track_problem(error) from None


@router.get(
    "/tma/tracks/{song_id}/lyrics",
    response_model=TmaTrackLyricsResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_track_lyrics(
    song_id: str,
    service: TrackPageService = Depends(get_track_page_service),
) -> TmaTrackLyricsResponse:
    """The whole lyrics of a track, whoever requested its album."""
    try:
        return TmaTrackLyricsResponse(**await service.lyrics(song_id))
    except OwnifyError as error:
        raise track_problem(error) from None


_EDIT_REFUSALS = {
    LyricsEditError.CHANGED: (status.HTTP_409_CONFLICT, Problem.LYRICS_CHANGED),
    LyricsEditError.BUSY: (status.HTTP_409_CONFLICT, Problem.LYRICS_BUSY),
    LyricsEditError.INVALID: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        Problem.INVALID_LINE,
    ),
}


@router.patch(
    "/tma/tracks/{song_id}/lyrics",
    response_model=TmaTrackLyricsResponse,
    dependencies=[Depends(verify_tma_user)],
)
async def tma_edit_lyrics(
    song_id: str,
    body: LyricsLineEdit,
    service: TrackPageService = Depends(get_track_page_service),
    editor: LyricsEditor = Depends(get_lyrics_editor),
) -> TmaTrackLyricsResponse:
    """Correct one line; the answer is the whole lyrics as they are now."""
    try:
        row = (await service.find(song_id)).row
        if row is None or not row.lyrics_file_path:
            raise ProblemError(
                status.HTTP_404_NOT_FOUND,
                Problem.LYRICS_NOT_FOUND,
                "No lyrics file for this track",
            )
        await editor.edit_line(
            row, body.index, body.text, body.translation, body.version
        )
        return TmaTrackLyricsResponse(**await service.lyrics(song_id))
    except LyricsEditError as refusal:
        raise ProblemError(*_EDIT_REFUSALS[refusal.reason], str(refusal)) from None
    except OwnifyError as error:
        raise track_problem(error) from None
    except OSError as error:
        logger.warning("the lyrics of %s cannot be written: %s", song_id, error)
        raise ProblemError(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            Problem.LYRICS_NOT_WRITTEN,
            "The lyrics file cannot be written",
        ) from None


@router.get("/tma/tracks/{song_id}/similar", response_model=TmaSimilarTracksResponse)
async def tma_similar_tracks(
    song_id: str,
    user: TmaUser = Depends(verify_tma_user),
    library: LibraryService = Depends(get_library_service),
    similar: SimilarTracksService = Depends(get_similar_tracks),
    lookup: LibraryLookup = Depends(get_library_lookup),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
    active: tuple[str, ...] = Depends(get_active_statuses),
) -> TmaSimilarTracksResponse:
    """Tracks people hear together with this one, and whether they are here."""
    try:
        facts = await library.get_song_facts(song_id)
        state, items = await similar.of(
            TrackQuery(
                str(facts.song["artist"] or ""),
                str(facts.song["title"] or ""),
                facts.recording_id,
            )
        )
        pairs = [(item["artist"], item["title"]) for item in items]
        owned = await lookup.find_songs(pairs)
    except OwnifyError as error:
        raise track_problem(error) from None
    requested = await _requested(session_factory, user.id, active) if items else []
    return TmaSimilarTracksResponse(
        state=state,
        items=[
            SimilarTrackItem(
                **item,
                song_id=song.song_id if song else None,
                album_id=song.album_id if song else None,
                request_id=None if song else _request_of(pair, requested),
            )
            for item, pair, song in zip(items, pairs, owned, strict=True)
        ],
    )


async def _requested(
    session_factory: async_sessionmaker[AsyncSession],
    telegram_user_id: int,
    active: Sequence[str],
) -> list[tuple[Pair, str]]:
    """The user's running requests of single tracks, by names."""
    async with session_factory() as session:
        rows = await repository.list_requests_by_user_statuses(
            session, telegram_user_id, list(active)
        )
    return [
        ((row.artist_name, row.track_title), row.id)
        for row in rows
        if row.artist_name and row.track_title
    ]


def _request_of(track: Pair, requested: list[tuple[Pair, str]]) -> str | None:
    return next((id_ for pair, id_ in requested if same_track(track, pair)), None)


def track_problem(error: OwnifyError) -> ProblemError:
    """``404`` for an id Navidrome does not know, ``502`` when it is down."""
    if not isinstance(error, ExternalServiceError):
        return ProblemError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            Problem.INVALID_REQUEST,
            error.message,
        )
    if is_not_found(error):
        return ProblemError(
            status.HTTP_404_NOT_FOUND,
            Problem.LIBRARY_ITEM_NOT_FOUND,
            "The library has no such track",
        )
    return navidrome_unavailable()
