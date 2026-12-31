"""Repeating a failed request: both branches, refusals, both entrances."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, NamedTuple

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.deps import verify_tma_user
from app.api.v1.router import router as v1_router
from app.config import get_settings
from app.core.problems import register_problem_handlers
from app.core.task_manager import TaskManager
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.base import Base
from app.extensions import ExtensionRegistry
from app.extensions.registry import RetryCard

HEADERS = {"X-Internal-Token": "test-token"}
USER = 7


class _Pipeline:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def schedule_retranslate(self, request_id: str, *_: Any, **__: Any) -> None:
        self.calls.append(request_id)


class _Env(NamedTuple):
    client: httpx.AsyncClient
    factory: async_sessionmaker[AsyncSession]
    pipeline: _Pipeline
    cards: list[RetryCard]

    async def failed(self, **fields: Any) -> str:
        """A failed request with ``fields``."""
        async with self.factory() as session:
            row = await repository.create_request(
                session,
                **{
                    "telegram_user_id": USER,
                    "source_type": "demo",
                    "text_query": "ok computer",
                    "status": "failed",
                    **fields,
                },
            )
        return str(row.id)

    async def retry(self, request_id: str, user: int = USER, **card: int) -> Any:
        return await self.client.post(
            f"/api/v1/requests/{request_id}/retry",
            json={"telegram_user_id": user, **card},
            headers=HEADERS,
        )


@pytest.fixture
async def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> AsyncIterator[_Env]:
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "7,8")
    get_settings.cache_clear()
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'retry.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    cards: list[RetryCard] = []

    async def repeat(state: Any, request: Any, card: RetryCard) -> str:
        cards.append(card)
        async with state.session_factory() as session:
            row = await repository.create_request(
                session,
                telegram_user_id=request.telegram_user_id,
                source_type=request.source_type,
                text_query=request.text_query,
            )
        return str(row.id)

    registry = ExtensionRegistry()
    registry.begin("demo")
    registry.add_retry_handler(["demo"], repeat)

    app = FastAPI()
    app.include_router(v1_router)
    register_problem_handlers(app)
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(id=USER, first_name="A")
    pipeline = _Pipeline()
    app.state.extensions = registry
    app.state.session_factory = factory
    app.state.task_manager = TaskManager()
    app.state.request_pipeline = pipeline
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    yield _Env(client, factory, pipeline, cards)

    await client.aclose()
    await app.state.task_manager.shutdown()
    await engine.dispose()
    get_settings.cache_clear()


async def test_the_input_is_requested_again_on_the_same_card(env: _Env) -> None:
    failed = await env.failed()

    answer = await env.retry(failed, telegram_chat_id=1, telegram_message_id=2)

    assert answer.status_code == 202
    assert answer.json()["request_id"] != failed
    assert answer.json()["status"] == "queued"
    assert env.cards == [RetryCard(1, 2)]
    async with env.factory() as session:
        old = await repository.get_request(session, failed)
    assert old is not None
    assert old.status == "failed"


async def test_a_second_tap_finds_the_first_one_running(env: _Env) -> None:
    failed = await env.failed()

    assert (await env.retry(failed)).status_code == 202
    again = await env.retry(failed)

    assert again.status_code == 409
    assert again.json()["code"] == "already_running"
    assert again.json()["params"] == {"what": "request"}
    assert len(env.cards) == 1


async def test_with_files_the_lyrics_run_again(env: _Env) -> None:
    failed = await env.failed(source_type="library", text_query=None)
    async with env.factory() as session:
        await repository.upsert_tracks_from_webhook(
            session,
            failed,
            [{"title": "Airbag", "track_number": 1, "file_path": "/m/1.flac"}],
        )

    answer = await env.retry(failed, telegram_chat_id=1, telegram_message_id=2)

    assert (answer.status_code, answer.json()["request_id"]) == (202, failed)
    assert env.pipeline.calls == [failed]
    assert env.cards == []
    async with env.factory() as session:
        row = await repository.get_request(session, failed)
    assert row is not None
    assert (row.telegram_chat_id, row.telegram_message_id) == (1, 2)


async def test_a_refused_repeat_leaves_the_card_alone(
    env: _Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LYRICS_TRANSLATION_ENABLED", "false")
    get_settings.cache_clear()
    failed = await env.failed(source_type="library", text_query=None)
    async with env.factory() as session:
        [track] = await repository.upsert_tracks_from_webhook(
            session,
            failed,
            [{"title": "Airbag", "track_number": 1, "file_path": "/m/1.flac"}],
        )
        await repository.update_track_lyrics_result(session, track.id, "untranslated")
        await repository.update_request_telegram_message(session, failed, 8, 9)

    answer = await env.retry(failed, telegram_chat_id=1, telegram_message_id=2)

    assert (answer.status_code, answer.json()["code"]) == (409, "translation_disabled")
    async with env.factory() as session:
        row = await repository.get_request(session, failed)
    assert row is not None
    assert (row.telegram_chat_id, row.telegram_message_id) == (8, 9)
    assert row.status == "failed"


@pytest.mark.parametrize(
    ("fields", "user", "code"),
    [
        ({"status": "completed"}, USER, "not_retryable"),
        ({"status": "importing"}, USER, "not_retryable"),
        ({"source_type": "library"}, USER, "not_retryable"),
        ({}, 8, "not_owner"),
    ],
)
async def test_refusals(env: _Env, fields: dict, user: int, code: str) -> None:
    answer = await env.retry(await env.failed(**fields), user)

    assert answer.json()["code"] == code
    assert env.cards == []


async def test_an_unknown_request(env: _Env) -> None:
    assert (await env.retry("0" * 32)).json()["code"] == "request_not_found"


async def test_the_mini_app_repeats_without_a_card(env: _Env) -> None:
    failed = await env.failed()

    answer = await env.client.post(f"/api/v1/tma/requests/{failed}/retry")

    assert answer.status_code == 202
    assert env.cards == [RetryCard()]


async def test_a_request_without_its_input_is_not_repeated(env: _Env) -> None:
    failed = await env.failed(text_query=None)

    answer = await env.retry(failed)

    assert (answer.status_code, answer.json()["code"]) == (409, "not_retryable")
    assert env.cards == []


async def test_the_lists_say_what_can_be_repeated(env: _Env) -> None:
    await env.failed()
    await env.failed(source_type="library")
    await env.failed(text_query=None)
    await env.failed(status="completed")

    answer = await env.client.get(
        "/api/v1/requests", params={"telegram_user_id": USER}, headers=HEADERS
    )

    assert [item["can_retry"] for item in answer.json()["items"]].count(True) == 1
    first = next(item for item in answer.json()["items"] if item["can_retry"])
    detail = await env.client.get(
        f"/api/v1/requests/{first['request_id']}",
        params={"telegram_user_id": USER},
        headers=HEADERS,
    )
    assert detail.json()["can_retry"] is True


async def test_history_takes_a_query_and_a_status(env: _Env) -> None:
    await env.failed(artist_name="Мещера")
    await env.failed(artist_name="Meschera", status="completed")

    async def found(**params: Any) -> Any:
        return await env.client.get(
            "/api/v1/requests",
            params={"telegram_user_id": USER, **params},
            headers=HEADERS,
        )

    assert (await found(q="meschera")).json()["total"] == 2
    assert (await found(q="meschera", status="failed")).json()["total"] == 1
    assert (await found(status="nonsense")).status_code == 422
