"""What works and what is not set up, for administrators."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel

from app.access.people import People
from app.api.deps import (
    ensure_admin,
    get_people,
    verify_internal_token,
    verify_tma_admin,
)
from app.checks.board import CheckBoard, CheckResult, CheckState
from app.core.problems import Problem, ProblemError

internal = APIRouter(tags=["checks"], dependencies=[Depends(verify_internal_token)])
tma = APIRouter(prefix="/tma", tags=["tma"], dependencies=[Depends(verify_tma_admin)])

# the page and the tile of the start page may show answers this old
MAX_AGE_SECONDS = 600.0


class CheckView(BaseModel):
    """One row; its name is ``label`` or the text of ``name``."""

    name: str
    label: str | None
    # the module it belongs to; null = the core
    extension: str | None
    state: CheckState
    # why it is not ok, as a problem code
    code: str | None
    params: dict[str, Any]


class ChecksResponse(BaseModel):
    # those that failed or miss something
    problems: int
    items: list[CheckView]


def get_board(request: Request) -> CheckBoard:
    board = getattr(request.app.state, "check_board", None)
    if board is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "The checks are not ready yet",
        )
    return board


@internal.post("/checks", response_model=ChecksResponse)
async def run_checks(
    telegram_user_id: int = Query(...),
    people: People = Depends(get_people),
    board: CheckBoard = Depends(get_board),
) -> ChecksResponse:
    """Look now (bot ``/doctor``)."""
    ensure_admin(people, telegram_user_id)
    return _response(await board.look())


@tma.get("/checks", response_model=ChecksResponse)
async def tma_read_checks(board: CheckBoard = Depends(get_board)) -> ChecksResponse:
    """The answers of the last look, unless they are old."""
    return _response(await board.look(MAX_AGE_SECONDS))


@tma.post("/checks", response_model=ChecksResponse)
async def tma_run_checks(board: CheckBoard = Depends(get_board)) -> ChecksResponse:
    """Look now."""
    return _response(await board.look())


def _response(results: list[CheckResult]) -> ChecksResponse:
    wrong = (CheckState.FAILED, CheckState.WARNING)
    return ChecksResponse(
        problems=sum(result.answer.state in wrong for result in results),
        items=[
            CheckView(
                name=result.name,
                label=result.label,
                extension=result.extension,
                state=result.answer.state,
                code=result.answer.code,
                params=dict(result.answer.params),
            )
            for result in results
        ],
    )
