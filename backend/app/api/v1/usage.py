"""What the language model was used for, and what that cost."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel, ConfigDict

from app.access.people import People, display_names
from app.api.deps import get_people, verify_internal_token, verify_tma_user
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser
from app.spending.usage import Usage

router = APIRouter()


class UseView(BaseModel):
    """``cost_usd`` is ``null`` when the prices were not set."""

    model_config = ConfigDict(from_attributes=True)

    calls: int
    tokens: int
    cost_usd: float | None


class UseByPeriod(BaseModel):
    """Calendar day, week from Monday and month, in the server's time zone."""

    today: UseView
    week: UseView
    month: UseView


class PersonUse(BaseModel):
    telegram_user_id: int
    name: str | None
    use: UseView


class NamedUse(BaseModel):
    name: str
    use: UseView


class ServerUse(UseByPeriod):
    """Everybody together; ``people``, ``extensions``, ``models``: this month."""

    # null = no budget
    budget_usd: float | None
    spent_today_usd: float | None
    # the budget is spent: nothing is translated until tomorrow
    paused: bool
    people: list[PersonUse]
    extensions: list[NamedUse]
    models: list[NamedUse]


class UsageResponse(BaseModel):
    own: UseByPeriod
    # for administrators only
    server: ServerUse | None = None


def get_usage(request: Request) -> Usage:
    usage = getattr(request.app.state, "usage", None)
    if usage is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "The usage is not ready yet",
        )
    return usage


@router.get(
    "/usage",
    response_model=UsageResponse,
    tags=["usage"],
    dependencies=[Depends(verify_internal_token)],
)
async def read_usage(
    telegram_user_id: int = Query(...),
    usage: Usage = Depends(get_usage),
    people: People = Depends(get_people),
) -> UsageResponse:
    """A person's use; an administrator sees the server's too (bot ``/cost``)."""
    return await _usage(usage, people, telegram_user_id)


@router.get("/tma/usage", response_model=UsageResponse, tags=["tma"])
async def tma_read_usage(
    user: TmaUser = Depends(verify_tma_user),
    usage: Usage = Depends(get_usage),
    people: People = Depends(get_people),
) -> UsageResponse:
    return await _usage(usage, people, user.id)


async def _usage(usage: Usage, people: People, user_id: int) -> UsageResponse:
    server: dict[str, Any] | None = None
    if people.is_admin(user_id):
        server = await usage.of_server(lambda ids: display_names(people, ids))
    return UsageResponse.model_validate(
        {"own": await usage.of_person(user_id), "server": server}
    )
