"""Who has access: ``.env``, invitations, removal, and the API of it."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.access.internal_calls import answers_of_internal_calls

from app.access.limits import Limits
from app.access.people import (
    InvitationInvalidError,
    NotRemovableError,
    People,
    UnknownPersonError,
    display_names,
)
from app.api.deps import verify_internal_token, verify_tma_user
from app.api.v1.router import router
from app.config import Settings, admin_user_ids, get_settings
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.db.models import Base, Invitation

ANN, BOB, EVE = 7, 8, 99
Factory = async_sessionmaker


def _settings(allowed: str = f"{ANN},{BOB}", admins: str = "") -> Settings:
    return Settings(telegram_allowed_user_ids=allowed, telegram_admin_user_ids=admins)


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'people.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def people(factory: Factory) -> People:
    people = People(_settings(), factory)
    await people.load()
    return people


@pytest.mark.parametrize(
    ("allowed", "admins", "expected"),
    [
        ("7,8", "", (7,)),
        ("7,8", "8", (8,)),
        ("7", " 8 , x,8,9", (8, 9)),
        ("", "", ()),
    ],
)
def test_the_administrators(
    allowed: str, admins: str, expected: tuple[int, ...]
) -> None:
    assert admin_user_ids(_settings(allowed, admins)) == expected


def test_an_administrator_always_has_access() -> None:
    people = People(_settings("7", "8"))
    assert people.everyone() == (7, 8)
    assert people.is_admin(8) and not people.is_admin(7)


async def test_an_invitation_lets_one_person_in(
    people: People, factory: Factory
) -> None:
    invitation = await people.invite(ANN)
    assert not people.allowed(EVE)
    assert await people.accept(invitation.token, EVE, " Eve  E ", "eve") is True
    assert people.everyone() == (ANN, BOB, EVE)
    person = people.person(EVE)
    assert (person.name, person.username, person.removable) == ("Eve E", "eve", True)
    with pytest.raises(InvitationInvalidError):
        await people.accept(invitation.token, 100, "Mallory", None)

    # a restart knows them
    again = People(_settings(), factory)
    await again.load()
    assert again.allowed(EVE) and not again.is_admin(EVE)


async def test_somebody_with_access_does_not_use_it_up(people: People) -> None:
    invitation = await people.invite(ANN)
    assert await people.accept(invitation.token, BOB, "Bob", None) is False
    assert await people.accept(invitation.token, EVE, "Eve", None) is True


async def test_the_token_is_not_stored(people: People) -> None:
    invitation = await people.invite(ANN)
    [row] = await people.open_invitations()
    assert row.id == invitation.id
    assert invitation.token not in str(vars(row))


async def test_revoked_and_expired(people: People, factory: Factory) -> None:
    revoked, expired = await people.invite(ANN), await people.invite(ANN)
    await people.revoke(revoked.id)
    async with factory() as session:
        await session.execute(
            update(Invitation)
            .where(Invitation.id == expired.id)
            .values(expires_at="2020-01-01T00:00:00.000000+00:00")
        )
        await session.commit()
    assert await people.open_invitations() == []
    for token in (revoked.token, expired.token, "nonsense"):
        with pytest.raises(InvitationInvalidError):
            await people.accept(token, EVE, "Eve", None)
    with pytest.raises(InvitationInvalidError):
        await people.revoke(revoked.id)


async def test_removing(people: People) -> None:
    await people.accept((await people.invite(ANN)).token, EVE, "Eve", None)
    await people.remove(EVE)
    assert not people.allowed(EVE)
    assert people.name_of(EVE) == "Eve"  # their requests keep a name
    with pytest.raises(UnknownPersonError):
        await people.remove(EVE)
    with pytest.raises(NotRemovableError):
        await people.remove(BOB)
    # and they may be invited again
    assert await people.accept((await people.invite(ANN)).token, EVE, "Eve", None)


async def test_names(people: People) -> None:
    await people.remember(BOB, "Bob", None)
    await people.remember(EVE, "Eve", None)  # a stranger leaves no trace
    await people.remember(ANN, None, "ann")
    assert display_names(people, [ANN, BOB, EVE]) == {BOB: "Bob"}


# ─── The API ─────────────────────────────────────────────────────────────────


async def _call(
    people: People,
    method: str,
    path: str,
    *,
    user: int = ANN,
    state: dict[str, Any] | None = None,
    **options: Any,
) -> httpx.Response:
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.state.people = people
    app.state.limits = Limits(_settings(), people, people._session_factory, ["queued"])
    for name, value in (state or {}).items():
        setattr(app.state, name, value)
    app.dependency_overrides[verify_internal_token] = lambda: None
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(id=user, first_name="A")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        return await client.request(method, f"/api/v1{path}", **options)


async def test_the_bot_invites_and_a_stranger_accepts(people: People) -> None:
    body = {"telegram_user_id": ANN}
    created = await _call(people, "POST", "/invitations", json=body)
    assert created.status_code == 201
    accept = {"token": created.json()["token"], "telegram_user_id": EVE, "name": "Eve"}
    answer = await _call(people, "POST", "/invitations/accept", json=accept)
    assert answer.json() == {"joined": True}
    access = await _call(people, "GET", "/access")
    assert access.json() == {"users": [ANN, BOB, EVE], "admins": [ANN]}
    accept["telegram_user_id"] = 100
    answer = await _call(people, "POST", "/invitations/accept", json=accept)
    assert (answer.status_code, answer.json()["code"]) == (404, "invitation_invalid")


async def test_a_removed_person_is_refused_at_once(
    people: People, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", "token")
    get_settings.cache_clear()
    await people.accept((await people.invite(ANN)).token, EVE, "Eve", None)
    await people.remove(EVE)
    # the bot may still believe that they have access
    answers = await answers_of_internal_calls(router, people, "token", EVE)
    get_settings.cache_clear()
    assert len(answers) > 20
    assert set(answers.values()) == {(403, "user_not_allowed")}, answers


async def test_the_name_of_the_bot(people: People, factory: Factory) -> None:
    assert people.bot_username is None
    answer = await _call(people, "PUT", "/bot", json={"username": "ownify_bot"})
    assert answer.status_code == 204
    again = People(get_settings(), factory)
    await again.load()
    assert people.bot_username == again.bot_username == "ownify_bot"


async def test_the_bot_revokes(people: People) -> None:
    invitation = await people.invite(ANN)
    path = f"/invitations/{invitation.id}?telegram_user_id="
    assert (await _call(people, "DELETE", f"{path}{BOB}")).status_code == 403
    assert (await _call(people, "DELETE", f"{path}{ANN}")).status_code == 204
    assert (await _call(people, "DELETE", f"{path}{ANN}")).status_code == 404


async def test_people_in_the_mini_app(people: People) -> None:
    created = await _call(people, "POST", "/tma/invitations")
    await people.remember(ANN, "Ann", None)
    listed = (await _call(people, "GET", "/tma/invitations")).json()["items"]
    assert [(item["id"], item["created_by"]) for item in listed] == [
        (created.json()["id"], "Ann")
    ]
    await people.accept(created.json()["token"], EVE, "Eve", "eve")
    items = (await _call(people, "GET", "/tma/people")).json()["items"]
    assert [(p["id"], p["is_admin"], p["removable"]) for p in items] == [
        (ANN, True, False),
        (BOB, False, False),
        (EVE, False, True),
    ]
    assert (await _call(people, "DELETE", f"/tma/people/{EVE}")).status_code == 204
    gone = await _call(people, "DELETE", f"/tma/people/{EVE}")
    assert (gone.status_code, gone.json()["code"]) == (404, "user_not_found")
    named = await _call(people, "DELETE", f"/tma/people/{BOB}")
    assert (named.status_code, named.json()["code"]) == (409, "not_removable")


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/tma/people"),
        ("DELETE", "/tma/people/8"),
        ("PATCH", "/tma/people/8"),
        ("GET", "/tma/invitations"),
        ("POST", "/tma/invitations"),
        ("DELETE", "/tma/invitations/1"),
    ],
)
async def test_only_for_administrators(people: People, method: str, path: str) -> None:
    answer = await _call(people, method, path, user=BOB)
    assert (answer.status_code, answer.json()["code"]) == (403, "admin_only")
