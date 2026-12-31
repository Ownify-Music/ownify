"""Limits per person: requests of the day and at once, tokens, exceptions."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.access.test_people import _call

from app.access.limits import DayUse, Limits, PersonLimits, RequestLimitError
from app.access.people import People
from app.api.deps import enforce_translation_limit, request_turn
from app.config import Settings
from app.core.problems import ProblemError
from app.db.models import Base, LlmUsage, Request

ANN, BOB, EVE = 7, 8, 9
Factory = async_sessionmaker
#: one in the morning in Moscow, still the day before in UTC
NOW = datetime(2026, 12, 25, 22, 0, tzinfo=UTC)
ACTIVE = ("queued", "importing")


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'limits.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


class _Server:
    def __init__(self, factory: Factory, **settings: Any) -> None:
        self.factory = factory
        self.now = NOW
        self.settings = Settings(
            telegram_allowed_user_ids=f"{ANN},{BOB},{EVE}",
            telegram_admin_user_ids="",
            tz="Europe/Moscow",
            **settings,
        )
        self.people = People(self.settings, factory)
        self.limits = Limits(
            self.settings, self.people, factory, ACTIVE, lambda: self.now
        )

    async def add(self, user: int = BOB, **values: Any) -> str:
        row = {"source_type": "link", "status": "completed", **values}
        row.setdefault("created_at", self.now.isoformat())
        async with self.factory() as session:
            request = Request(telegram_user_id=user, **row)
            session.add(request)
            await session.commit()
            return str(request.id)


async def test_without_limits_nothing_is_refused(factory: Factory) -> None:
    server = _Server(factory)
    await server.add(status="queued")
    await server.limits.check_request(BOB)
    assert server.limits.of(BOB) == PersonLimits()


async def test_the_day_begins_at_midnight_of_the_server(factory: Factory) -> None:
    server = _Server(factory, user_max_requests_per_day=2)
    yesterday = NOW - timedelta(hours=1, minutes=5)
    for _ in range(3):
        await server.add(created_at=yesterday.isoformat())
    parent = await server.add()
    # neither the parts of a playlist nor what a scan found
    await server.add(parent_request_id=parent)
    await server.add(source_type="library")
    await server.limits.check_request(BOB)

    await server.add()
    with pytest.raises(RequestLimitError) as refused:
        await server.limits.check_request(BOB)
    assert (refused.value.code, refused.value.limit) == ("daily_limit", 2)
    await server.limits.check_request(EVE)
    await server.limits.check_request(ANN)  # an administrator

    server.now += timedelta(days=1)
    await server.limits.check_request(BOB)


async def test_requests_at_once_count_whatever_their_day(factory: Factory) -> None:
    server = _Server(factory, user_max_active_requests=1)
    old = (NOW - timedelta(days=3)).isoformat()
    await server.add(status="importing", created_at=old)
    with pytest.raises(RequestLimitError) as refused:
        await server.limits.check_request(BOB)
    assert refused.value.code == "active_limit"
    assert (await server.limits.use_today([BOB, EVE])) == {
        BOB: DayUse(requests=0, active=1),
        EVE: DayUse(),
    }


async def test_a_person_may_have_other_limits(factory: Factory) -> None:
    server = _Server(factory, user_max_requests_per_day=1)
    await server.add()
    await server.people.set_limits(BOB, {"max_requests_per_day": 0})
    await server.limits.check_request(BOB)
    await server.people.set_limits(BOB, {"max_requests_per_day": None})
    with pytest.raises(RequestLimitError):
        await server.limits.check_request(BOB)


async def test_tokens_are_shared_by_all_runs_and_kept(factory: Factory) -> None:
    server = _Server(factory, user_max_llm_tokens_per_day=100)
    meter = await server.limits.meter(BOB)
    assert await server.limits.meter(BOB) is meter
    meter.add(60)
    await server.limits.save(BOB)
    meter.add(40)
    assert meter.spent
    await server.limits.save(BOB)
    await server.limits.save(BOB)

    # another start
    limits = Limits(server.settings, server.people, factory, ACTIVE, lambda: NOW)
    assert (await limits.use_today([BOB]))[BOB].llm_tokens == 100
    assert (await limits.meter(BOB)).spent
    async with factory() as session:
        row = await session.get(LlmUsage, ("2026-12-26", BOB))
        assert row is not None and (row.calls, row.tokens) == (2, 100)

    server.now += timedelta(days=1)
    assert not (await server.limits.meter(BOB)).spent


async def test_the_refusals_of_the_api(factory: Factory) -> None:
    server = _Server(
        factory, user_max_requests_per_day=1, user_max_llm_tokens_per_day=5
    )
    async with request_turn(server.limits, BOB):
        pass
    await enforce_translation_limit(server.limits, BOB)
    await server.add()
    (await server.limits.meter(BOB)).add(5)
    with pytest.raises(ProblemError) as refused:
        async with request_turn(server.limits, BOB):
            pytest.fail("a request was made")
    assert (refused.value.status_code, refused.value.params) == (429, {"limit": 1})
    with pytest.raises(ProblemError) as refused:
        await enforce_translation_limit(server.limits, BOB)
    assert refused.value.code == "translation_limit"
    # an application without them, as in a test
    async with request_turn(None, BOB):
        pass


async def test_requests_at_the_same_moment_are_counted(factory: Factory) -> None:
    server = _Server(factory, user_max_requests_per_day=1)

    async def make(user: int) -> bool:
        try:
            async with server.limits.request_turn(user):
                await asyncio.sleep(0)  # what making one takes
                await server.add(user=user)
        except RequestLimitError:
            return False
        return True

    made = await asyncio.gather(*(make(BOB) for _ in range(8)), make(EVE))
    assert made.count(True) == 2 and made[-1]


async def test_an_administrator_sees_and_sets_them(factory: Factory) -> None:
    people = _Server(factory).people
    path = f"/tma/people/{BOB}"
    body = {"requests_per_day": 5, "llm_tokens_per_day": 0}
    person = (await _call(people, "PATCH", path, json=body)).json()
    assert person["own_limits"] == {**body, "active_requests": None}
    assert person["limits"]["requests_per_day"] == 5
    assert person["use"] == {"requests": 0, "active": 0, "llm_tokens": 0}
    # what is left out stays
    person = (await _call(people, "PATCH", path, json={"active_requests": 2})).json()
    assert person["own_limits"]["requests_per_day"] == 5
    wrong = await _call(people, "PATCH", path, json={"requests_per_day": -1})
    assert wrong.status_code == 422
    nobody = await _call(people, "PATCH", "/tma/people/404", json=body)
    assert nobody.status_code == 404
