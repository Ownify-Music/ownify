"""What a shared link leads to, and asking for a release that is gone."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any, NamedTuple

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.deps import verify_internal_token
from app.api.v1.router import router
from app.core.errors import ExternalServiceError
from app.core.problems import register_problem_handlers
from app.db import repository
from app.db.models import Base, Request
from app.extensions import ExtensionRegistry
from app.extensions.registry import RetryCard
from app.library.album_quality import LibraryEntry

ANN, BOB = 7, 8
DONE, GONE, SCANNED, RUNNING, LIST = (letter * 32 for letter in "abcde")


class _Library:
    """Knows the album of ``DONE`` and nothing else."""

    down = False

    async def get_album(self, album_id: str) -> dict[str, Any]:
        if self.down:
            raise ExternalServiceError("navidrome getAlbum: down")
        if album_id != "al-1":
            raise ExternalServiceError("failed", details={"subsonic_code": 70})
        return {"artist": "Kino", "name": "Noch", "format": "FLAC 16/44.1"}

    async def find_album(self, artist: str, album: str) -> LibraryEntry | None:
        return LibraryEntry("al-1", None) if album == "Noch" else None


class _World(NamedTuple):
    client: httpx.AsyncClient
    library: _Library
    cards: list[RetryCard]

    async def follow(self, payload: str) -> tuple[int, dict[str, Any]]:
        answer = await self.client.get(f"/api/v1/shared/{payload}")
        return answer.status_code, answer.json()

    async def request(self, payload: str, user: int = BOB) -> httpx.Response:
        body = {"telegram_user_id": user, "telegram_message_id": 2}
        return await self.client.post(f"/api/v1/shared/{payload}/request", json=body)


def _row(request_id: str, **fields: Any) -> Request:
    now = "2026-12-25T10:00:00+00:00"
    values = {
        "id": request_id,
        "telegram_user_id": ANN,
        "source_type": "demo",
        "request_type": "album",
        "status": "completed",
        "text_query": request_id,
        "artist_name": "Kino",
        "album_name": "Noch",
        "audio_quality": "FLAC 16/44.1",
        "created_at": now,
        "updated_at": now,
    }
    return Request(**{**values, **fields})


@pytest.fixture
async def world(tmp_path: Path) -> AsyncIterator[_World]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'shared.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    gone = {"deleted_at": "2026-12-25T11:00:00+00:00"}
    async with factory() as session:
        session.add_all(
            [
                _row(DONE, request_type="track", track_title="Mama"),
                _row(GONE, **gone),
                _row(SCANNED, source_type="library", **gone),
                _row(RUNNING, status="importing"),
                _row(LIST, request_type="playlist"),
            ]
        )
        await session.commit()
    cards: list[RetryCard] = []

    async def again(state: Any, request: Any, card: RetryCard) -> str:
        cards.append(card)
        async with factory() as session:
            row = await repository.create_request(
                session,
                telegram_user_id=card.telegram_user_id,
                source_type=request.source_type,
                text_query=request.text_query,
            )
        return str(row.id)

    registry = ExtensionRegistry()
    registry.begin("demo")
    registry.add_retry_handler(["demo"], again)
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    library = _Library()
    app.state.session_factory = factory
    app.state.library_service = library
    app.state.extensions = registry
    app.dependency_overrides[verify_internal_token] = lambda: SimpleNamespace()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        yield _World(client, library, cards)
    await engine.dispose()


async def test_an_album_and_a_request(world: _World) -> None:
    album = {
        "artist_name": "Kino",
        "album_name": "Noch",
        "track_title": None,
        "quality": "FLAC 16/44.1",
        "album_id": "al-1",
        "can_request": False,
    }
    assert await world.follow("al_al-1") == (200, album)
    # nothing tells whose request it was
    assert await world.follow(f"req_{DONE}") == (200, {**album, "track_title": "Mama"})


@pytest.mark.parametrize(
    "payload",
    ["al_other", "req_x", f"req_{'f' * 32}", f"req_{RUNNING}", f"req_{LIST}", DONE],
)
async def test_links_that_lead_nowhere(world: _World, payload: str) -> None:
    status, body = await world.follow(payload)
    assert (status, body["code"]) == (404, "nothing_shared")


async def test_the_library_does_not_answer(world: _World) -> None:
    world.library.down = True
    status, body = await world.follow("al_al-1")
    assert (status, body["code"]) == (502, "navidrome_unavailable")


async def test_a_release_that_is_gone_becomes_a_request_of_ones_own(
    world: _World,
) -> None:
    _, gone = await world.follow(f"req_{GONE}")
    assert (gone["album_id"], gone["quality"], gone["can_request"]) == (
        None,
        None,
        True,
    )

    assert (await world.request(f"req_{GONE}")).status_code == 202
    assert world.cards == [RetryCard(None, 2, BOB)]
    # a second tap finds the first request; another person has their own
    again = await world.request(f"req_{GONE}")
    assert (again.status_code, again.json()["code"]) == (409, "already_running")
    assert (await world.request(f"req_{GONE}", user=9)).status_code == 202


async def test_what_cannot_be_requested(world: _World) -> None:
    for payload in (f"req_{SCANNED}", f"req_{DONE}", "al_al-1"):
        answer = await world.request(payload)
        assert (answer.status_code, answer.json()["code"]) == (409, "not_retryable")
    assert world.cards == []
