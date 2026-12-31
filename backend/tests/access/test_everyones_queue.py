"""The queue of everybody: titles, progress and names, no way into a request."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.access.people import People
from app.api.deps import verify_internal_token, verify_tma_user
from app.api.v1.router import router
from app.config import Settings
from app.core.tma_auth import TmaUser
from app.db.models import Base, Request

ANN, BOB, GONE = 7, 8, 9
_FIELDS = {
    "request_id",
    "own",
    "person",
    "status",
    "request_type",
    "artist_name",
    "album_name",
    "track_title",
    "percent",
    "created_at",
}


def _row(name: str, user: int, minute: int, **fields: Any) -> Request:
    return Request(
        **{
            "id": name,
            "telegram_user_id": user,
            "source_type": "link",
            "request_type": "album",
            "status": "importing",
            "album_name": name,
            "created_at": f"2026-12-25T10:{minute:02}:00+00:00",
            "updated_at": f"2026-12-25T10:{minute:02}:00+00:00",
            **fields,
        }
    )


@pytest.fixture
async def client(tmp_path: Path) -> AsyncIterator[httpx.AsyncClient]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'queue.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        session.add_all(
            [
                _row("of-ann", ANN, 1),
                _row("of-bob", BOB, 2),
                _row("of-gone", GONE, 3),
                _row("list", BOB, 4, request_type="playlist"),
                _row("part", BOB, 5, parent_request_id="list"),
                _row("done", BOB, 6, status="completed"),
            ]
        )
        await session.commit()
    people = People(Settings(telegram_allowed_user_ids=f"{ANN},{BOB}"), factory)
    await people.load()
    await people.remember(BOB, "Bob", None)

    app = FastAPI()
    app.include_router(router)
    app.state.session_factory = factory
    app.state.people = people
    app.state.progress_reporter = SimpleNamespace(
        get_last_percent=lambda request_id: 40 if request_id == "of-bob" else None
    )
    app.dependency_overrides[verify_internal_token] = lambda: None
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(id=ANN, first_name="A")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        yield client
    await engine.dispose()


async def test_everybody_is_named_and_only_the_own_request_opens(
    client: httpx.AsyncClient,
) -> None:
    answer = (await client.get("/api/v1/tma/queue/everyone")).json()

    assert answer["total"] == 4
    assert [item["album_name"] for item in answer["items"]] == [
        "list",
        "of-gone",
        "of-bob",
        "of-ann",
    ]
    _, gone, bob, ann = answer["items"]
    assert set(bob) == _FIELDS
    assert (bob["request_id"], bob["own"], bob["person"]) == (None, False, "Bob")
    assert bob["percent"] == 40
    assert (ann["request_id"], ann["own"], ann["person"]) == ("of-ann", True, None)
    assert (gone["own"], gone["person"]) == (False, None)


async def test_the_bot_gets_the_newest_and_how_many_there_are(
    client: httpx.AsyncClient,
) -> None:
    answer = await client.get(
        "/api/v1/queue", params={"telegram_user_id": BOB, "limit": 1}
    )
    body = answer.json()
    assert body["total"] == 4
    [item] = body["items"]
    assert (item["request_id"], item["own"]) == ("list", True)
