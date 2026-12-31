"""``/tma/glossary``: the answers and the refusals."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.deps import verify_tma_user
from app.api.v1.router import router
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.db.base import Base
from app.lyrics.glossary import Glossary

_URL = "/api/v1/tma/glossary"
_TERM = {"artist": "Kino", "language": "en", "original": "a", "translation": "b"}


@pytest.fixture
async def client(tmp_path: Path) -> AsyncIterator[httpx.AsyncClient]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.state.glossary = Glossary(
        async_sessionmaker(engine, expire_on_commit=False), tmp_path
    )
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(id=7, first_name="A")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
    await engine.dispose()


async def test_a_term_from_its_birth_to_its_end(client: httpx.AsyncClient) -> None:
    asked = {"artist": "Kino", "language": "en"}
    saved = (await client.put(f"{_URL}/terms", json=_TERM)).json()
    term = {"id": saved["term"]["id"], "original": "a", "translation": "b"}
    assert saved == {"term": {**term, "note": None}, "affected": 0}
    assert (await client.get(_URL)).json() == {
        "artists": [{"key": "kino", "name": "Kino", "terms": 1}]
    }
    terms = (await client.get(f"{_URL}/terms", params=asked)).json()
    assert terms == [saved["term"]]
    assert (await client.get(f"{_URL}/hints", params=asked)).json() == []

    gone = await client.delete(f"{_URL}/terms/{term['id']}")
    assert (gone.status_code, gone.content) == (204, b"")
    again = await client.delete(f"{_URL}/terms/{term['id']}")
    assert (again.status_code, again.json()["code"]) == (404, "term_not_found")


async def test_refusals(client: httpx.AsyncClient) -> None:
    for answer in (
        await client.put(f"{_URL}/terms", json={**_TERM, "original": " "}),
        await client.get(f"{_URL}/terms", params={"artist": "?", "language": "en"}),
        await client.get(f"{_URL}/hints", params={"artist": "a", "language": "qq"}),
    ):
        assert (answer.status_code, answer.json()["code"]) == (422, "invalid_term")
