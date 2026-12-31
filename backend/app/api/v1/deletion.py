"""Deleting from the library: the Mini App by ids, the bot by a request."""

from __future__ import annotations

from collections.abc import Awaitable
from typing import Any

from fastapi import APIRouter, Depends, Query, status

from app.access.owners import ensure_owner
from app.api.deps import (
    get_library_deletion,
    get_session_factory,
    verify_internal_token,
    verify_tma_user,
)
from app.api.library_schemas import DeletionPreview, DeletionResult, DeletionTargets
from app.api.v1.tracks import track_problem
from app.core.errors import OwnifyError
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser
from app.db import repository
from app.library.deletion import DeletionRefusedError, LibraryDeletion

router = APIRouter()

_REFUSALS = {
    DeletionRefusedError.BUSY: (
        status.HTTP_409_CONFLICT,
        Problem.ALBUM_BUSY,
        "A request is still working on these files",
    ),
    DeletionRefusedError.NOT_REGISTERED: (
        status.HTTP_409_CONFLICT,
        Problem.NOT_REGISTERED,
        "Ownify does not know the files; a library scan registers them",
    ),
    DeletionRefusedError.NOT_ALLOWED: (
        status.HTTP_403_FORBIDDEN,
        Problem.ADMIN_ONLY,
        "Somebody else requested this too: only an administrator may delete it",
    ),
}


@router.post(
    "/tma/library/delete/preview", response_model=DeletionPreview, tags=["tma"]
)
async def preview_deletion(
    body: DeletionTargets,
    user: TmaUser = Depends(verify_tma_user),
    deletion: LibraryDeletion = Depends(get_library_deletion),
) -> DeletionPreview:
    """What deleting albums and songs would do."""
    found = await _answer(deletion.preview(body.albums, body.songs, user.id))
    return DeletionPreview(**found)


@router.post("/tma/library/delete", response_model=DeletionResult, tags=["tma"])
async def delete_from_library(
    body: DeletionTargets,
    user: TmaUser = Depends(verify_tma_user),
    deletion: LibraryDeletion = Depends(get_library_deletion),
) -> DeletionResult:
    """Delete albums and songs: files, lyrics and rows."""
    done = await _answer(deletion.delete(body.albums, body.songs, user.id))
    return DeletionResult(**done)


async def own_request(
    request_id: str,
    telegram_user_id: int = Query(...),
    session_factory: Any = Depends(get_session_factory),
) -> tuple[str, int]:
    async with session_factory() as session:
        row = await repository.get_request(session, request_id)
    if row is None:
        raise ProblemError(
            status.HTTP_404_NOT_FOUND, Problem.REQUEST_NOT_FOUND, "Request not found"
        )
    ensure_owner(row, telegram_user_id)
    return request_id, telegram_user_id


@router.get(
    "/requests/{request_id}/deletion",
    response_model=DeletionPreview,
    dependencies=[Depends(verify_internal_token)],
    tags=["requests"],
)
async def preview_request_deletion(
    target: tuple[str, int] = Depends(own_request),
    deletion: LibraryDeletion = Depends(get_library_deletion),
) -> DeletionPreview:
    """What deleting the files of a request would do (bot)."""
    return DeletionPreview(**await _answer(deletion.preview_request(*target)))


@router.delete(
    "/requests/{request_id}/files",
    response_model=DeletionResult,
    dependencies=[Depends(verify_internal_token)],
    tags=["requests"],
)
async def delete_request_files(
    target: tuple[str, int] = Depends(own_request),
    deletion: LibraryDeletion = Depends(get_library_deletion),
) -> DeletionResult:
    """Delete the files of a request; the request stays in the history (bot)."""
    return DeletionResult(**await _answer(deletion.delete_request(*target)))


async def _answer(work: Awaitable[dict[str, Any]]) -> dict[str, Any]:
    try:
        return await work
    except DeletionRefusedError as refusal:
        raise ProblemError(*_REFUSALS[refusal.reason]) from None
    except OwnifyError as error:
        raise track_problem(error) from None
