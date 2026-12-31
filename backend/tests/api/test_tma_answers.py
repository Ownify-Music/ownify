"""Mini App: answering a request's question, translating it, the detail fields."""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping
from types import SimpleNamespace
from typing import Any, NamedTuple
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.db.models  # noqa: F401
from app.api.deps import verify_tma_user
from app.api.v1.router import router as v1_router
from app.config import get_settings
from app.core.task_manager import TaskManager
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.base import Base
from app.library.album_quality import LibraryEntry

USER_ID = 123


class _Processor:
    def __init__(self) -> None:
        self.resumed: list[str] = []
        self.retranslated: list[tuple[str, Mapping[str, str] | None]] = []

    async def resume_confirmed(self, request_id: str) -> None:
        self.resumed.append(request_id)

    async def schedule_retranslate(
        self,
        request_id: str,
        overrides: Mapping[str, str] | None = None,
        is_retranslate: bool = True,
        single_track_id: int | None = None,
    ) -> None:
        self.retranslated.append((request_id, overrides))


class _Notifier:
    def __init__(self) -> None:
        self.cancelled: list[dict[str, Any]] = []

    async def notify_request_cancelled(self, **kwargs: Any) -> bool:
        self.cancelled.append(kwargs)
        return True


class _Env(NamedTuple):
    client: httpx.AsyncClient
    factory: async_sessionmaker[AsyncSession]
    processor: _Processor
    notifier: _Notifier


@pytest.fixture
async def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> AsyncIterator[_Env]:
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", "t")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    get_settings.cache_clear()
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'tma.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    app = FastAPI()
    app.include_router(v1_router)
    app.state.session_factory = factory
    app.state.library_service = SimpleNamespace(
        find_album=AsyncMock(return_value=LibraryEntry("al-1", "cover-1"))
    )
    app.state.task_manager = TaskManager()
    processor, notifier = _Processor(), _Notifier()
    app.state.request_pipeline = processor
    app.state.tg_notifier = notifier
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=USER_ID, first_name="Tester"
    )
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield _Env(client, factory, processor, notifier)
    await client.aclose()
    await app.state.task_manager.shutdown()
    await engine.dispose()
    get_settings.cache_clear()


# ─── Detail fields ───────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_detail_counts_the_untranslated_tracks(env: _Env) -> None:
    async with env.factory() as session:
        row = await repository.create_request(session, USER_ID, "link", "https://a")
        tracks = await repository.upsert_tracks_from_webhook(
            session,
            row.id,
            [{"title": f"T{n}", "track_number": n} for n in (1, 2)],
        )
        await repository.update_track_lyrics_result(
            session, tracks[0].id, "untranslated"
        )

    body = (await env.client.get(f"/api/v1/tma/requests/{row.id}")).json()

    assert body["untranslated_tracks"] == 1
    assert body["translation_available"] is True
    # nothing is in the library before the import
    assert (body["album_id"], body["cover_art_id"]) == (None, None)


@pytest.mark.asyncio
async def test_detail_names_the_album_in_the_library(env: _Env) -> None:
    async with env.factory() as session:
        row = await repository.create_request(session, USER_ID, "link", "https://a")
        await repository.update_request_status(session, row.id, "completed")

    body = (await env.client.get(f"/api/v1/tma/requests/{row.id}")).json()

    assert (body["album_id"], body["cover_art_id"]) == ("al-1", "cover-1")


# ─── Retranslate ───────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_retranslate_from_the_mini_app(env: _Env) -> None:
    async with env.factory() as session:
        row = await repository.create_request(session, USER_ID, "link", "https://r")
        tracks = await repository.upsert_tracks_from_webhook(
            session,
            row.id,
            [
                {
                    "title": "T1",
                    "track_number": 1,
                    "file_path": "/music/a/01 - T1.flac",
                }
            ],
        )
        await repository.update_track_lyrics_result(
            session, tracks[0].id, "untranslated"
        )
        await repository.update_request_status(session, row.id, "completed")

    response = await env.client.post(
        f"/api/v1/tma/requests/{row.id}/retranslate", json={"language": "de"}
    )

    assert response.status_code == 202
    assert response.json()["reprocessed_tracks"] == 1
    assert env.processor.retranslated == [(row.id, {"target_language": "de"})]


@pytest.mark.asyncio
async def test_retranslate_of_chosen_tracks_only(env: _Env) -> None:
    async with env.factory() as session:
        row = await repository.create_request(session, USER_ID, "link", "https://r")
        tracks = await repository.upsert_tracks_from_webhook(
            session,
            row.id,
            [
                {"title": f"T{n}", "track_number": n, "file_path": f"/music/{n}.flac"}
                for n in (1, 2, 3)
            ],
        )
        ids = [track.id for track in tracks]
        for track_id in ids:
            await repository.update_track_lyrics_result(session, track_id, "failed")
        await repository.update_request_status(session, row.id, "completed")

    response = await env.client.post(
        f"/api/v1/tma/requests/{row.id}/retranslate", json={"tracks": ids[1:2]}
    )

    assert response.status_code == 202
    assert response.json()["reprocessed_tracks"] == 1
    assert response.json()["skipped_tracks"] == 2
    async with env.factory() as session:
        found = await repository.get_request_with_tracks(session, row.id)
    assert [track.lyrics_status for track in found.tracks] == [
        "failed",
        "pending",
        "failed",
    ]


@pytest.mark.asyncio
async def test_lyrics_of_one_track_from_the_mini_app(env: _Env) -> None:
    async with env.factory() as session:
        row = await repository.create_request(session, USER_ID, "link", "https://r")
        tracks = await repository.upsert_tracks_from_webhook(
            session,
            row.id,
            [
                {"title": f"T{n}", "track_number": n, "file_path": f"/music/{n}.flac"}
                for n in (1, 2)
            ],
        )
        for track in tracks:
            await repository.update_track_lyrics_result(session, track.id, "translated")
        await repository.update_request_status(session, row.id, "completed")

    url = f"/api/v1/tma/requests/{row.id}/tracks/2/retry-lyrics"
    refused = await env.client.post(url, json={})
    accepted = await env.client.post(url, json={"force": True, "language": "de"})

    assert refused.status_code == 409
    assert accepted.status_code == 202
    assert accepted.json()["track_number"] == 2
    assert env.processor.retranslated == [(row.id, {"target_language": "de"})]


@pytest.mark.asyncio
async def test_corrected_lyrics_are_replaced_only_on_purpose(env: _Env) -> None:
    async with env.factory() as session:
        row = await repository.create_request(session, USER_ID, "link", "https://r")
        tracks = await repository.upsert_tracks_from_webhook(
            session,
            row.id,
            [
                {"title": f"T{n}", "track_number": n, "file_path": f"/music/{n}.flac"}
                for n in (1, 2)
            ],
        )
        for track in tracks:
            await repository.update_track_lyrics_result(
                session, track.id, "translated", file_path=f"/music/{track.id}.lrc"
            )
        path = f"/music/{tracks[0].id}.lrc"
        await repository.mark_lyrics_edited(session, path)
        await repository.update_request_status(session, row.id, "completed")
    url = f"/api/v1/tma/requests/{row.id}"

    album = await env.client.post(f"{url}/retranslate", json={"force": True})
    assert album.json()["reprocessed_tracks"] == 1
    assert (album.json()["skipped_tracks"], album.json()["edited_tracks"]) == (1, 1)

    async with env.factory() as session:
        await repository.update_request_status(session, row.id, "completed")
    retry = f"{url}/tracks/1/retry-lyrics"
    assert (await env.client.post(retry, json={"force": True})).status_code == 409
    # asked for on purpose, it needs no `force`
    answer = await env.client.post(retry, json={"replace_edited": True})
    assert answer.status_code == 202
    async with env.factory() as session:
        found = await repository.get_request_with_tracks(session, row.id)
        assert [track.lyrics_edited_at for track in found.tracks] == [None, None]
        assert await repository.lyrics_edited_at(session, path) is None


@pytest.mark.asyncio
async def test_retranslate_of_a_foreign_request_is_403(env: _Env) -> None:
    async with env.factory() as session:
        row = await repository.create_request(session, 999, "link", "https://r")

    response = await env.client.post(
        f"/api/v1/tma/requests/{row.id}/retranslate", json={}
    )

    assert response.status_code == 403
