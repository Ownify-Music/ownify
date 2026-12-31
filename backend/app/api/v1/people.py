"""Access: who has it, invitations, and the people of the server.

The bot's routes name the acting user; the Mini App's take them from the
initData. Everything but accepting an invitation is for administrators.
"""

from __future__ import annotations

from collections.abc import Awaitable, Sequence
from dataclasses import asdict

from fastapi import APIRouter, Depends, Query, status

from app.access.limits import Limits
from app.access.people import (
    InvitationInvalidError,
    NotRemovableError,
    People,
    UnknownPersonError,
)
from app.api.deps import (
    ensure_admin,
    get_limits,
    get_people,
    verify_internal_token,
    verify_tma_admin,
)
from app.api.people_schemas import (
    AccessResponse,
    ActingUser,
    BotReport,
    InvitationAccept,
    InvitationAccepted,
    InvitationCreated,
    InvitationItem,
    InvitationList,
    LimitsItem,
    LimitsPatch,
    OwnLimitsItem,
    PeopleList,
    PersonItem,
    UseItem,
)
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser

internal = APIRouter(tags=["people"], dependencies=[Depends(verify_internal_token)])
tma = APIRouter(prefix="/tma", tags=["tma"])


@internal.get("/access", response_model=AccessResponse)
async def read_access(people: People = Depends(get_people)) -> AccessResponse:
    """Everybody who may use the server (the bot asks again and again)."""
    return AccessResponse(users=list(people.everyone()), admins=list(people.admins))


@internal.put("/bot", status_code=status.HTTP_204_NO_CONTENT)
async def report_bot(body: BotReport, people: People = Depends(get_people)) -> None:
    """Keep the bot's user name: the Mini App makes links with it."""
    await people.name_bot(body.username)


@internal.post(
    "/invitations",
    response_model=InvitationCreated,
    status_code=status.HTTP_201_CREATED,
)
async def create_invitation(
    body: ActingUser, people: People = Depends(get_people)
) -> InvitationCreated:
    """A new link for one person (bot ``/invite``)."""
    ensure_admin(people, body.telegram_user_id)
    return await _invite(people, body.telegram_user_id)


@internal.delete("/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_invitation(
    invitation_id: int,
    telegram_user_id: int = Query(...),
    people: People = Depends(get_people),
) -> None:
    """Make a link worthless (bot)."""
    ensure_admin(people, telegram_user_id)
    await _answer(people.revoke(invitation_id))


@internal.post("/invitations/accept", response_model=InvitationAccepted)
async def accept_invitation(
    body: InvitationAccept, people: People = Depends(get_people)
) -> InvitationAccepted:
    """Give a stranger access for the token of their link."""
    joined = await _answer(
        people.accept(body.token, body.telegram_user_id, body.name, body.username)
    )
    return InvitationAccepted(joined=joined)


@tma.get("/invitations", response_model=InvitationList)
async def tma_invitations(
    _user: TmaUser = Depends(verify_tma_admin), people: People = Depends(get_people)
) -> InvitationList:
    """The links that still work."""
    return InvitationList(
        items=[
            InvitationItem(
                id=row.id,
                created_at=row.created_at,
                expires_at=row.expires_at,
                created_by=people.name_of(row.created_by),
            )
            for row in await people.open_invitations()
        ]
    )


@tma.post(
    "/invitations",
    response_model=InvitationCreated,
    status_code=status.HTTP_201_CREATED,
)
async def tma_create_invitation(
    user: TmaUser = Depends(verify_tma_admin), people: People = Depends(get_people)
) -> InvitationCreated:
    """A new link for one person."""
    return await _invite(people, user.id)


@tma.delete("/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def tma_revoke_invitation(
    invitation_id: int,
    _user: TmaUser = Depends(verify_tma_admin),
    people: People = Depends(get_people),
) -> None:
    """Make a link worthless."""
    await _answer(people.revoke(invitation_id))


@tma.get("/people", response_model=PeopleList)
async def tma_people(
    _user: TmaUser = Depends(verify_tma_admin),
    people: People = Depends(get_people),
    limits: Limits = Depends(get_limits),
) -> PeopleList:
    """Everybody who has access, with their limits and what they used today."""
    return PeopleList(items=await _persons(people, limits, people.everyone()))


@tma.patch("/people/{telegram_user_id}", response_model=PersonItem)
async def tma_change_limits(
    telegram_user_id: int,
    body: LimitsPatch,
    _user: TmaUser = Depends(verify_tma_admin),
    people: People = Depends(get_people),
    limits: Limits = Depends(get_limits),
) -> PersonItem:
    """Limits of one person; ``null`` = those of the server, 0 = none."""
    changes = {
        f"max_{name}": value
        for name, value in body.model_dump(exclude_unset=True).items()
    }
    await _answer(people.set_limits(telegram_user_id, changes))
    return (await _persons(people, limits, [telegram_user_id]))[0]


@tma.delete("/people/{telegram_user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def tma_remove_person(
    telegram_user_id: int,
    _user: TmaUser = Depends(verify_tma_admin),
    people: People = Depends(get_people),
) -> None:
    """Take the access of an invited person."""
    await _answer(people.remove(telegram_user_id))


async def _persons(
    people: People, limits: Limits, user_ids: Sequence[int]
) -> list[PersonItem]:
    use = await limits.use_today(user_ids)
    items = []
    for user_id in user_ids:
        values = asdict(people.person(user_id))
        items.append(
            PersonItem(
                id=values.pop("telegram_user_id"),
                **values,
                limits=LimitsItem(**asdict(limits.of(user_id))),
                own_limits=OwnLimitsItem(**people.limits_of(user_id)._asdict()),
                use=UseItem(**asdict(use[user_id])),
            )
        )
    return items


async def _invite(people: People, telegram_user_id: int) -> InvitationCreated:
    return InvitationCreated(**asdict(await people.invite(telegram_user_id)))


async def _answer[T](work: Awaitable[T]) -> T:
    try:
        return await work
    except InvitationInvalidError:
        raise ProblemError(
            status.HTTP_404_NOT_FOUND,
            Problem.INVITATION_INVALID,
            "The invitation is not valid",
        ) from None
    except UnknownPersonError:
        raise ProblemError(
            status.HTTP_404_NOT_FOUND, Problem.USER_NOT_FOUND, "Nobody has this id"
        ) from None
    except NotRemovableError:
        raise ProblemError(
            status.HTTP_409_CONFLICT,
            Problem.NOT_REMOVABLE,
            "Named in .env, so only a change there removes them",
        ) from None
