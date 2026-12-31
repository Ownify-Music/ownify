"""A change of a request is told once it is committed, and only then."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db import repository
from app.db.base import Base
from app.db.request_changes import RequestChange, on_request_change


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    await engine.dispose()


@pytest.fixture
def told() -> Iterator[list[RequestChange]]:
    changes: list[RequestChange] = []
    remove = on_request_change(changes.append)
    yield changes
    remove()


async def test_what_is_committed_is_told(
    session: AsyncSession, told: list[RequestChange]
) -> None:
    request = await repository.create_request(session, 5, "link")
    await repository.update_request_status(session, request.id, "importing")
    refused = await repository.update_request_status(
        session, request.id, "failed", only_from=["queued"]
    )
    assert refused is None
    assert told == [
        RequestChange(request.id, 5, "queued"),
        RequestChange(request.id, 5, "importing"),
    ]


async def test_an_open_change_waits(
    session: AsyncSession, told: list[RequestChange]
) -> None:
    request = await repository.create_request(session, 5, "link")
    told.clear()
    await repository.update_request_status(
        session, request.id, "importing", commit=False
    )
    assert told == []
    await session.commit()
    assert [change.status for change in told] == ["importing"]

    await repository.update_request_status(session, request.id, "failed", commit=False)
    await session.rollback()
    await session.commit()
    assert [change.status for change in told] == ["importing"]


async def test_a_follower_that_fails_stops_nothing(session: AsyncSession) -> None:
    def fail(_change: RequestChange) -> None:
        raise RuntimeError

    remove = on_request_change(fail)
    try:
        request = await repository.create_request(session, 5, "link")
    finally:
        remove()
    assert request.status == "queued"
