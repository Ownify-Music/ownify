"""The glossary: how words of an artist's songs are translated."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import get_glossary, verify_tma_user
from app.api.lyrics_schemas import (
    GlossaryArtistItem,
    GlossaryHint,
    GlossaryResponse,
    GlossaryTermEdit,
    GlossaryTermItem,
    GlossaryTermSaved,
)
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser
from app.lyrics.glossary import Glossary, GlossaryError

router = APIRouter(
    prefix="/tma/glossary", tags=["tma"], dependencies=[Depends(verify_tma_user)]
)

_REFUSALS = {
    GlossaryError.INVALID: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        Problem.INVALID_TERM,
    ),
    GlossaryError.FULL: (status.HTTP_422_UNPROCESSABLE_CONTENT, Problem.GLOSSARY_FULL),
    GlossaryError.NOT_FOUND: (status.HTTP_404_NOT_FOUND, Problem.TERM_NOT_FOUND),
}


def _refused(error: GlossaryError) -> ProblemError:
    return ProblemError(*_REFUSALS[error.reason], str(error))


@router.get("", response_model=GlossaryResponse)
async def read_glossary(glossary: Glossary = Depends(get_glossary)) -> GlossaryResponse:
    """The artists with terms."""
    return GlossaryResponse(
        artists=[
            GlossaryArtistItem(**artist._asdict())
            for artist in await glossary.artists()
        ]
    )


@router.get("/terms", response_model=list[GlossaryTermItem])
async def read_terms(
    artist: str = Query(max_length=200),
    language: str = Query(max_length=10),
    glossary: Glossary = Depends(get_glossary),
) -> list[GlossaryTermItem]:
    """The terms of an artist for one language of the lyrics."""
    try:
        terms = await glossary.terms(artist, language)
    except GlossaryError as error:
        raise _refused(error) from None
    return [GlossaryTermItem.model_validate(term) for term in terms]


@router.put("/terms", response_model=GlossaryTermSaved)
async def save_term(
    body: GlossaryTermEdit,
    user: TmaUser = Depends(verify_tma_user),
    glossary: Glossary = Depends(get_glossary),
) -> GlossaryTermSaved:
    """Add or change a term; how many translated songs contain it."""
    try:
        term = await glossary.save(
            artist=body.artist,
            language=body.language,
            original=body.original,
            translation=body.translation,
            note=body.note,
            telegram_user_id=user.id,
            term_id=body.id,
        )
    except GlossaryError as error:
        raise _refused(error) from None
    return GlossaryTermSaved(
        term=GlossaryTermItem.model_validate(term),
        affected=await glossary.affected(term),
    )


@router.delete("/terms/{term_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_term(
    term_id: int, glossary: Glossary = Depends(get_glossary)
) -> Response:
    """Forget a term; translations made with it stay."""
    try:
        await glossary.delete(term_id)
    except GlossaryError as error:
        raise _refused(error) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/hints", response_model=list[GlossaryHint])
async def read_hints(
    artist: str = Query(max_length=200),
    language: str = Query(max_length=10),
    glossary: Glossary = Depends(get_glossary),
) -> list[GlossaryHint]:
    """Lines several songs share that were translated in different ways."""
    try:
        hints = await glossary.hints(artist, language)
    except GlossaryError as error:
        raise _refused(error) from None
    return [GlossaryHint(**hint._asdict()) for hint in hints]
