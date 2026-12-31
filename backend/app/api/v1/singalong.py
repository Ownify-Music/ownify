"""Singing along in the Mini App: word lyrics and the copy without a voice."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, status

from app.api.deps import get_singalong, verify_tma_user
from app.api.singalong_schemas import SungLine, SungLinesResponse, SungWord
from app.api.v1.trim import row_of_song
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser
from app.db.models import Track
from app.singalong.service import NotAllowedError, Part, Singalong

router = APIRouter(prefix="/tma/tracks/{song_id}", tags=["tma"])


@router.get("/words", response_model=SungLinesResponse)
async def tma_words(
    row: Track | None = Depends(row_of_song),
    singalong: Singalong = Depends(get_singalong),
) -> SungLinesResponse:
    """The lyrics with the time of every word; no lines without them."""
    return SungLinesResponse(
        lines=[
            SungLine(
                time_ms=line.time_ms,
                text=line.text,
                words=[SungWord(**asdict(word)) for word in line.words],
                second=line.second,
            )
            for line in await singalong.words(row)
        ]
    )


@router.delete("/{part}", status_code=status.HTTP_204_NO_CONTENT)
async def tma_remove_singalong(
    part: Part,
    row: Track | None = Depends(row_of_song),
    user: TmaUser = Depends(verify_tma_user),
    singalong: Singalong = Depends(get_singalong),
) -> None:
    """Remove the copy without the voice, or the times of the words."""
    try:
        await singalong.remove(row, part, user.id)
    except NotAllowedError:
        raise ProblemError(
            status.HTTP_403_FORBIDDEN,
            Problem.ADMIN_ONLY,
            "Somebody else requested this too: only an administrator may remove it",
        ) from None
