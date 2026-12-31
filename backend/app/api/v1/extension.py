"""What the modules' containers call: reports, the language model, the library,
the lyrics and the files of its tracks.

The token in ``X-Extension-Token`` says which container it is. It reaches its
own jobs only, and the services its manifest names in ``needs``.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from fastapi import APIRouter, Depends, Header, Query, Request, status
from fastapi.responses import FileResponse

from app.api.deps import (
    get_action_service,
    get_library_lookup,
    get_library_service,
    get_navidrome_client,
    get_remote_directory,
    get_singalong,
)
from app.core.errors import OwnifyError
from app.core.navidrome_client import NavidromeClient, is_not_found
from app.core.problems import Problem, ProblemError, navidrome_unavailable
from app.db.models import Track
from app.library.listening import ListeningHistory
from app.library.lookup import LibraryLookup
from app.library.service import LibraryService
from app.lyrics.llm_client import LlmCallLimitError
from app.lyrics.word_lines import Word
from app.remote.actions import ActionService
from app.remote.directory import RemoteDirectory
from app.remote.llm import LlmNotConfiguredError, RemoteLlm
from app.remote.protocol import (
    TOKEN_HEADER,
    JobReport,
    LibraryAlbum,
    LlmAnswer,
    LlmRequest,
    LookupAnswer,
    LookupRequest,
    PlayedTrack,
    PlayedTracks,
    PreviousResults,
    Service,
    SungLyrics,
    SungLyricsLine,
    TargetTrack,
    WordTimes,
)
from app.singalong.instrumental import InstrumentalError
from app.singalong.service import Singalong

# the Subsonic code of an id that does not exist

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/extension", tags=["extension"])


def verify_extension(
    request: Request, token: str | None = Header(default=None, alias=TOKEN_HEADER)
) -> str:
    """The name of the container the token belongs to."""
    directory = getattr(request.app.state, "remote_directory", None)
    name = directory.name_of_token(token) if directory is not None else None
    if name is None:
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED,
            Problem.AUTH_INVALID,
            "Invalid extension token",
        )
    return name


def needs(service: Service) -> Callable[..., str]:
    """The container of the call, whose manifest must name ``service``."""

    def permitted(
        name: str = Depends(verify_extension),
        directory: RemoteDirectory = Depends(get_remote_directory),
    ) -> str:
        manifest = directory.known(name)
        if manifest is None or service not in manifest.needs:
            raise ProblemError(
                status.HTTP_403_FORBIDDEN,
                Problem.EXTENSION_NOT_PERMITTED,
                f"the manifest of {name!r} does not name {service!r}",
            )
        return name

    return permitted


def _library_error(error: OwnifyError) -> ProblemError:
    if is_not_found(error):
        return ProblemError(
            status.HTTP_404_NOT_FOUND, Problem.LIBRARY_ITEM_NOT_FOUND, "No such album"
        )
    return navidrome_unavailable()


def _no_such_job() -> ProblemError:
    return ProblemError(
        status.HTTP_404_NOT_FOUND, Problem.REQUEST_NOT_FOUND, "Job not found"
    )


@router.post("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def report_job(
    job_id: str,
    body: JobReport,
    name: str = Depends(verify_extension),
    actions: ActionService = Depends(get_action_service),
) -> None:
    """Progress of a job, its result or its failure."""
    outcome = await actions.report(name, job_id, body)
    if outcome == "unknown":
        raise _no_such_job()
    if outcome == "finished":
        raise ProblemError(
            status.HTTP_409_CONFLICT, Problem.WRONG_STATE, "The job has ended"
        )


@router.get("/jobs/{job_id}/previous", response_model=PreviousResults)
async def previous_results(
    job_id: str,
    limit: int = Query(default=5, ge=1, le=20),
    name: str = Depends(verify_extension),
    actions: ActionService = Depends(get_action_service),
) -> PreviousResults:
    """Results of the same user's earlier jobs of this action."""
    results = await actions.previous(name, job_id, limit)
    if results is None:
        raise _no_such_job()
    return PreviousResults(results=results)


@router.post("/llm", response_model=LlmAnswer)
async def ask_llm(
    body: LlmRequest, request: Request, name: str = Depends(needs("llm"))
) -> LlmAnswer:
    """One request to the language model of the server."""
    llm: RemoteLlm = request.app.state.remote_llm
    try:
        return LlmAnswer(text=await llm.answer(name, body))
    except LlmNotConfiguredError:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.LLM_UNAVAILABLE,
            "LLM_API_KEY is empty",
        ) from None
    except LlmCallLimitError as error:
        raise ProblemError(
            status.HTTP_429_TOO_MANY_REQUESTS, Problem.LLM_LIMIT_REACHED, error.message
        ) from None
    except OwnifyError as error:
        raise ProblemError(
            status.HTTP_502_BAD_GATEWAY, Problem.LLM_UNAVAILABLE, error.message
        ) from None


@router.get("/library/played", response_model=PlayedTracks)
async def played_tracks(
    days: int = Query(default=7, ge=1, le=90),
    limit: int = Query(default=50, ge=1, le=200),
    navidrome: NavidromeClient = Depends(get_navidrome_client),
    _name: str = Depends(needs("library")),
) -> PlayedTracks:
    """What was played within the last days, the most played first."""
    try:
        songs = await ListeningHistory(navidrome).played(days, limit)
    except OwnifyError as error:
        raise _library_error(error) from None
    return PlayedTracks(
        tracks=[
            PlayedTrack(
                artist=song.artist,
                title=song.title,
                album=song.album,
                plays=song.plays,
                played=song.played.isoformat(),
            )
            for song in songs
        ]
    )


@router.get("/library/albums/{album_id}", response_model=LibraryAlbum)
async def library_album(
    album_id: str,
    library: LibraryService = Depends(get_library_service),
    _name: str = Depends(needs("library")),
) -> LibraryAlbum:
    """One album of the library with its tracks."""
    try:
        album = await library.get_album(album_id)
    except OwnifyError as error:
        raise _library_error(error) from None
    return LibraryAlbum(
        artist=album["artist"],
        name=album["name"],
        year=album["year"],
        genre=album["genre"],
        tracks=[
            TargetTrack(
                title=song["title"],
                artist=album["artist"],
                disc_number=song["disc_number"],
                track_number=song["track_number"],
            )
            for song in album["songs"]
        ],
    )


@router.post("/library/lookup", response_model=LookupAnswer)
async def library_lookup(
    body: LookupRequest,
    lookup: LibraryLookup = Depends(get_library_lookup),
    _name: str = Depends(needs("library")),
) -> LookupAnswer:
    """For every track the album of the library that has it, or ``null``."""
    try:
        found = await lookup.find([(item.artist, item.title) for item in body.tracks])
    except OwnifyError as error:
        raise _library_error(error) from None
    return LookupAnswer(found=found)


async def _track(singalong: Singalong, path: str) -> Track:
    track = await singalong.track(path)
    if track is None:
        raise ProblemError(
            status.HTTP_404_NOT_FOUND, Problem.TRACK_NOT_FOUND, "No such track"
        )
    return track


@router.get("/lyrics", response_model=SungLyrics)
async def sung_lyrics(
    path: str,
    singalong: Singalong = Depends(get_singalong),
    _name: str = Depends(needs("lyrics")),
) -> SungLyrics:
    """The original of a track's lyrics, a line per sung line."""
    found = await singalong.original(await _track(singalong, path))
    if found is None:
        raise ProblemError(
            status.HTTP_404_NOT_FOUND, Problem.LYRICS_NOT_FOUND, "No lyrics to sing"
        )
    return SungLyrics(
        language=found.language,
        lines=[SungLyricsLine(time_ms=at, text=text) for at, text in found.lines],
    )


@router.put("/lyrics/words", status_code=status.HTTP_204_NO_CONTENT)
async def store_word_times(
    body: WordTimes,
    singalong: Singalong = Depends(get_singalong),
    _name: str = Depends(needs("lyrics")),
) -> None:
    """Write when every word of a track is sung."""
    fits = await singalong.take_words(
        await _track(singalong, body.path),
        [
            (
                line.time_ms,
                [Word(word.start_ms, word.end_ms, word.text) for word in line.words],
            )
            for line in body.lines
        ],
        body.duration_ms,
    )
    if not fits:
        raise ProblemError(
            status.HTTP_409_CONFLICT,
            Problem.LYRICS_CHANGED,
            "The words do not fit the track or its lyrics as they are now",
        )


@router.get("/files", response_class=FileResponse)
async def track_file(
    path: str,
    singalong: Singalong = Depends(get_singalong),
    _name: str = Depends(needs("files")),
) -> FileResponse:
    """The audio file of a track."""
    track = await _track(singalong, path)
    return FileResponse(str(track.file_path), media_type="application/octet-stream")


@router.put("/files/instrumental", status_code=status.HTTP_204_NO_CONTENT)
async def store_instrumental(
    path: str,
    request: Request,
    singalong: Singalong = Depends(get_singalong),
    _name: str = Depends(needs("files")),
) -> None:
    """The copy of a track without its voice: a FLAC file as the body."""
    track = await _track(singalong, path)
    try:
        await singalong.take_instrumental(track, request.stream())
    except InstrumentalError as error:
        raise ProblemError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, Problem.INVALID_REQUEST, str(error)
        ) from None
    except OSError as error:
        logger.warning("no instrumental beside %s: %s", path, error)
        raise ProblemError(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            Problem.EXTENSION_FAILED,
            "The file cannot be written",
        ) from None
