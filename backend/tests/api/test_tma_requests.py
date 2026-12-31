"""The queue, the history and one request in the Mini App."""

from __future__ import annotations

import asyncio

import pytest
from tests.api.tma_world import DbEnv, StubReporter, auth_headers, make_request

from app.db.models import Request as RequestRow
from app.db.repository import (
    update_request_status,
    upsert_tracks_from_webhook,
)


@pytest.mark.asyncio
async def test_queue_returns_active_requests_newest_first(db_env: DbEnv) -> None:
    first = await make_request(db_env.factory, status_value="importing")
    await asyncio.sleep(0.01)
    second = await make_request(db_env.factory, status_value="queued")
    await asyncio.sleep(0.01)
    await make_request(db_env.factory, status_value="completed")

    db_env.app.state.progress_reporter = StubReporter({first: 63})

    response = await db_env.client.get("/api/v1/tma/queue", headers=auth_headers())

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["request_id"] for item in items] == [second, first]
    assert items[0]["percent"] is None
    assert items[1]["percent"] == 63
    assert items[1]["status"] == "importing"
    assert all(item["status"] != "completed" for item in items)
    assert set(items[0]) == {
        "request_id",
        "status",
        "artist_name",
        "album_name",
        "request_type",
        "track_title",
        "percent",
        "created_at",
        "error",
        "error_code",
        "error_params",
        "cover_art_id",
    }


async def test_a_playlist_stands_for_its_parts_until_it_is_finished(
    db_env: DbEnv,
) -> None:
    db_env.app.state.request_statuses = ("queued", "asking", "completed")
    db_env.app.state.waiting_statuses = ("asking",)
    parent = await make_request(db_env.factory)
    parts = [
        await make_request(db_env.factory, status_value=value)
        for value in ("queued", "asking")
    ]
    async with db_env.factory() as session:
        for part in parts:
            row = await session.get(RequestRow, part)
            row.parent_request_id = parent
        await session.commit()

    async def queue() -> set[str]:
        answer = await db_env.client.get("/api/v1/tma/queue", headers=auth_headers())
        return {item["request_id"] for item in answer.json()["items"]}

    assert await queue() == {parent, parts[1]}

    async with db_env.factory() as session:
        await update_request_status(session, parent, "completed")
    assert await queue() == set(parts)


@pytest.mark.asyncio
async def test_queue_without_reporter_percent_is_null(db_env: DbEnv) -> None:
    await make_request(db_env.factory, status_value="importing")
    db_env.app.state.progress_reporter = None

    response = await db_env.client.get("/api/v1/tma/queue", headers=auth_headers())

    assert response.status_code == 200
    assert response.json()["items"][0]["percent"] is None


@pytest.mark.asyncio
async def test_queue_requires_init_data(db_env: DbEnv) -> None:
    response = await db_env.client.get("/api/v1/tma/queue")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_history_returns_all_statuses_paginated(db_env: DbEnv) -> None:
    for status_value in ("queued", "completed", "failed"):
        await make_request(db_env.factory, status_value=status_value)
        await asyncio.sleep(0.01)

    response = await db_env.client.get(
        "/api/v1/tma/history", params={"limit": 2}, headers=auth_headers()
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["items"][0]["status"] == "failed"
    assert "percent" not in body["items"][0]
    assert set(body["items"][0]) == {
        "request_id",
        "status",
        "artist_name",
        "album_name",
        "request_type",
        "track_title",
        "created_at",
        "error_code",
        "error_params",
        "can_retry",
        "deleted_at",
        "cover_art_id",
    }

    tail = await db_env.client.get(
        "/api/v1/tma/history",
        params={"limit": 2, "offset": 2},
        headers=auth_headers(),
    )
    assert tail.status_code == 200
    assert len(tail.json()["items"]) == 1


@pytest.mark.asyncio
async def test_history_rejects_invalid_pagination(db_env: DbEnv) -> None:
    zero = await db_env.client.get(
        "/api/v1/tma/history", params={"limit": 0}, headers=auth_headers()
    )
    assert zero.status_code == 422

    over = await db_env.client.get(
        "/api/v1/tma/history", params={"limit": 101}, headers=auth_headers()
    )
    assert over.status_code == 422


@pytest.mark.asyncio
async def test_request_detail_returns_full_schema(db_env: DbEnv) -> None:
    request_id = await make_request(db_env.factory)
    async with db_env.factory() as session:
        await upsert_tracks_from_webhook(
            session,
            request_id,
            [
                {
                    "title": "Airbag",
                    "track_number": 1,
                    "file_path": "/music/Radiohead/01 - Airbag.flac",
                }
            ],
        )

    response = await db_env.client.get(
        f"/api/v1/tma/requests/{request_id}", headers=auth_headers()
    )

    assert response.status_code == 200
    body = response.json()
    assert body["request_id"] == request_id
    assert body["status"] == "queued"
    assert body["source_type"] == "text"
    assert body["gapless_verified"] is None
    assert body["tracks"][0]["title"] == "Airbag"
    assert body["tracks"][0]["lyrics_status"] == "pending"
    assert body["tracks"][0]["rg_track_gain"] is None


@pytest.mark.asyncio
async def test_request_detail_returns_the_quality(db_env: DbEnv) -> None:
    from app.db.repository import update_request_quality, update_request_resolution

    request_id = await make_request(db_env.factory)
    async with db_env.factory() as session:
        await update_request_resolution(session, request_id, "Мещера", "Альбом")
        await update_request_quality(session, request_id, "FLAC 24/96", False)
        await upsert_tracks_from_webhook(
            session,
            request_id,
            [
                {
                    "title": "Песня",
                    "track_number": 1,
                    "file_path": "/music/x.flac",
                    "codec": "flac",
                    "bit_depth": 24,
                    "sample_rate": 96000,
                    "bitrate_kbps": 2900,
                    "lossy": False,
                }
            ],
        )

    body = (
        await db_env.client.get(
            f"/api/v1/tma/requests/{request_id}", headers=auth_headers()
        )
    ).json()

    assert (body["audio_quality"], body["lossy"]) == ("FLAC 24/96", False)
    track = body["tracks"][0]
    assert (track["codec"], track["bit_depth"], track["sample_rate"]) == (
        "flac",
        24,
        96000,
    )
    assert (track["lossy"], track["lyrics_source"]) == (False, None)


@pytest.mark.asyncio
async def test_request_detail_unknown_returns_404(db_env: DbEnv) -> None:
    response = await db_env.client.get(
        f"/api/v1/tma/requests/{'a' * 32}", headers=auth_headers()
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Request not found"}


@pytest.mark.asyncio
async def test_request_detail_foreign_user_returns_403(db_env: DbEnv) -> None:
    request_id = await make_request(db_env.factory, user_id=999)

    response = await db_env.client.get(
        f"/api/v1/tma/requests/{request_id}", headers=auth_headers()
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Request belongs to another user"}
