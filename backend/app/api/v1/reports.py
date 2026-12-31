"""What of the library has lyrics, and what a translation would take."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict

from app.api.deps import (
    get_library_statistics,
    verify_internal_token,
    verify_tma_user,
)
from app.core.problems import Problem, ProblemError
from app.library.statistics import LibraryStatistics
from app.lyrics.lyrics_sites import LYRICS_SITES
from app.spending.estimate import Estimates, TrackEstimate

router = APIRouter()


class LyricsProviderShare(BaseModel):
    name: str
    label: str
    tracks: int


class LyricsCoverageResponse(BaseModel):
    """Tracks of the library; ``synced``, ``plain``, ``instrumental`` and
    ``missing`` add up to ``tracks``."""

    tracks: int
    synced: int
    plain: int
    instrumental: int
    missing: int
    # those with a translation, synced or plain
    translated: int
    # who had the lyrics, the most first; lyrics that lay beside the file, or
    # were found before this was written down, are in none of them
    providers: list[LyricsProviderShare]


class TranslationEstimateResponse(BaseModel):
    """What one track takes on average; ``cost_usd`` needs the prices."""

    model_config = ConfigDict(from_attributes=True)

    calls: float
    tokens: float
    cost_usd: float | None


@router.get(
    "/reports/lyrics-coverage",
    response_model=LyricsCoverageResponse,
    tags=["library"],
    dependencies=[Depends(verify_internal_token)],
)
async def lyrics_coverage(
    request: Request,
    statistics: LibraryStatistics = Depends(get_library_statistics),
) -> LyricsCoverageResponse:
    """Lyrics of the whole library (bot ``/coverage``)."""
    coverage = await statistics.lyrics_coverage()
    if coverage is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "The lyrics could not be counted",
        )
    labels = {site.name: site.label for site in LYRICS_SITES}
    extensions = getattr(request.app.state, "extensions", None)
    for source in extensions.lyrics_sources if extensions else ():
        labels.update(getattr(source, "labels", {}))
    providers = [
        LyricsProviderShare(**share, label=labels.get(share["name"], share["name"]))
        for share in coverage["providers"]
    ]
    return LyricsCoverageResponse(**{**coverage, "providers": providers})


@router.get(
    "/tma/translation-estimate",
    response_model=TranslationEstimateResponse,
    tags=["tma"],
    dependencies=[Depends(verify_tma_user)],
)
async def tma_translation_estimate(request: Request) -> TrackEstimate:
    """Shown where a translation is offered; times the number of tracks."""
    estimates: Estimates | None = getattr(request.app.state, "estimates", None)
    if estimates is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "The estimates are not ready yet",
        )
    return await estimates.per_track()
