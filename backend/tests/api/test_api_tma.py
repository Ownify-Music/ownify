"""The library in the Mini App."""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from tests.api.tma_world import (
    ALLOWED_ID,
    BOT_TOKEN,
    JPEG_BYTES,
    DbEnv,
    Env,
    StubNavidrome,
    auth_headers,
    build_app,
    init_data,
    make_request,
)

from app.config import get_settings
from app.core.errors import ExternalServiceError
from app.db.repository import (
    upsert_tracks_from_webhook,
)


@pytest.mark.asyncio
async def test_weekly_album(env: Env) -> None:
    class _Weekly:
        album: dict[str, Any] | None = None
        error: Exception | None = None

        async def current(self) -> dict[str, Any] | None:
            if self.error:
                raise self.error
            return self.album

    weekly = _Weekly()
    env.app.state.weekly_album_service = weekly
    url = "/api/v1/tma/weekly-album"

    assert (await env.client.get(url)).status_code == 401
    assert (await env.client.get(url, headers=auth_headers())).json() == {"album": None}
    weekly.album = {
        "id": "al-1",
        "name": "Ha",
        "artist": "Bo",
        "artist_id": "ar-1",
        "year": 1987,
        "cover_art_id": None,
        "song_count": 9,
        "duration_s": 2000,
        "songs": [],
    }
    shown = (await env.client.get(url, headers=auth_headers())).json()["album"]
    assert (shown["id"], shown["year"]) == ("al-1", 1987)
    assert "songs" not in shown
    weekly.error = ExternalServiceError("down")
    assert (await env.client.get(url, headers=auth_headers())).status_code == 502


@pytest.mark.asyncio
async def test_artists_returns_index(env: Env) -> None:
    response = await env.client.get("/api/v1/tma/artists", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["items"][0] == {
        "id": "54",
        "name": "Radiohead",
        "album_count": 8,
        "cover_art_id": None,
    }


@pytest.mark.asyncio
async def test_artists_without_header_returns_401(env: Env) -> None:
    response = await env.client.get("/api/v1/tma/artists")

    assert response.status_code == 401
    assert response.json() == {"detail": "Missing initData"}


@pytest.mark.asyncio
async def test_artists_non_allowlisted_returns_403(env: Env) -> None:
    stranger = {"id": 999, "first_name": "stranger"}
    response = await env.client.get(
        "/api/v1/tma/artists",
        headers={"X-Telegram-Init-Data": init_data(user=stranger)},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_artists_navidrome_down_returns_502(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", str(ALLOWED_ID))
    monkeypatch.setenv("TMA_DEV_MODE", "false")
    get_settings.cache_clear()

    app = build_app(StubNavidrome(fail=True), dev_mode=False)
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    try:
        response = await client.get("/api/v1/tma/artists", headers=auth_headers())
    finally:
        await client.aclose()
        get_settings.cache_clear()

    assert response.status_code == 502


@pytest.mark.asyncio
async def test_artist_detail_returns_artist_with_albums(env: Env) -> None:
    response = await env.client.get("/api/v1/tma/artists/54", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == "54"
    assert body["name"] == "Radiohead"
    assert body["albums"] == [
        {
            "id": "12",
            "name": "OK Computer",
            "artist": "Radiohead",
            "artist_id": "54",
            "year": 1997,
            "track_count": 12,
            "duration_ms": 2_580_000,
            "cover_art_id": "al-12",
            "genre": None,
            "quality": None,
            "format": None,
        }
    ]


@pytest.mark.asyncio
async def test_albums_returns_page(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/albums",
        params={"type": "newest", "size": 5, "offset": 10},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["offset"] == 10
    assert body["size"] == 5
    assert body["items"][0]["name"] == "OK Computer"
    assert body["items"][0]["duration_ms"] == 2_580_000


@pytest.mark.asyncio
async def test_albums_defaults(env: Env) -> None:
    response = await env.client.get("/api/v1/tma/albums", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["offset"] == 0
    assert body["size"] == 30


@pytest.mark.asyncio
async def test_albums_of_a_genre_and_the_genres(env: Env) -> None:
    headers = auth_headers()
    genres = await env.client.get("/api/v1/tma/genres", headers=headers)
    assert genres.json() == {"items": [{"name": "Rock", "albums": 1, "tracks": 12}]}

    for genre, found in (("Rock", 1), ("Jazz", 0)):
        response = await env.client.get(
            "/api/v1/tma/albums", params={"genre": genre}, headers=headers
        )
        assert len(response.json()["items"]) == found


@pytest.mark.asyncio
async def test_statistics_for_the_mini_app_and_the_bot(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Statistics:
        async def read(self) -> dict[str, Any]:
            return {"albums": 3, "lyrics": None, "genres": []}

    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", "stats-token")
    get_settings.cache_clear()
    env.client._transport.app.state.library_statistics = Statistics()  # type: ignore[attr-defined]
    expected = {
        **dict.fromkeys(("artists", "tracks", "size_bytes", "lyrics")),
        "albums": 3,
        "genres": [],
    }

    shown = await env.client.get("/api/v1/tma/stats", headers=auth_headers())
    assert shown.json() == expected
    assert (await env.client.get("/api/v1/tma/stats")).status_code == 401
    told = await env.client.get(
        "/api/v1/stats", headers={"X-Internal-Token": "stats-token"}
    )
    assert told.json() == expected
    assert (await env.client.get("/api/v1/stats")).status_code == 401


@pytest.mark.asyncio
async def test_albums_unknown_type_returns_422(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/albums",
        params={"type": "bogus"},
        headers=auth_headers(),
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_albums_size_over_100_returns_422(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/albums",
        params={"size": 101},
        headers=auth_headers(),
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_albums_negative_offset_returns_422(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/albums",
        params={"offset": -1},
        headers=auth_headers(),
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_album_detail_returns_album_with_songs(env: Env) -> None:
    response = await env.client.get("/api/v1/tma/albums/12", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "OK Computer"
    assert body["genre"] == "Alternative Rock"
    assert body["songs"] == [
        {
            "id": "101",
            "title": "Airbag",
            "track_number": 1,
            "duration_ms": 284_000,
            "suffix": "flac",
            "bit_rate": 983,
            "size_bytes": 35_000_000,
            "disc_number": None,
            "format": "FLAC",
            "lyrics_status": None,
            "source_language": None,
            "synced": None,
            "track_id": None,
        }
    ]


@pytest.mark.asyncio
async def test_cover_art_returns_bytes_with_cache_header(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/cover-art", params={"id": "al-12", "size": 300}
    )

    assert response.status_code == 200
    assert response.content == JPEG_BYTES
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "private, max-age=86400"


@pytest.mark.asyncio
async def test_cover_art_unknown_id_returns_404(env: Env) -> None:
    response = await env.client.get("/api/v1/tma/cover-art", params={"id": "missing"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Cover art not found"}


@pytest.mark.asyncio
async def test_cover_art_404_is_mapped_from_the_status_code_not_the_text(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A message that merely mentions "HTTP 404" is not a missing cover."""
    navidrome = env.app.state.navidrome_client

    async def _misleading(art_id: str, size: int | None = None) -> bytes:
        raise ExternalServiceError(
            "navidrome getCoverArt failed: HTTP 404 upstream",
            details={"status_code": 500},
        )

    monkeypatch.setattr(navidrome, "get_cover_art", _misleading)

    response = await env.client.get("/api/v1/tma/cover-art", params={"id": "x"})

    assert response.status_code == 502


@pytest.mark.asyncio
async def test_cover_art_missing_id_returns_422(env: Env) -> None:
    response = await env.client.get("/api/v1/tma/cover-art")

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_cover_art_navidrome_down_returns_502(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", str(ALLOWED_ID))
    monkeypatch.setenv("TMA_DEV_MODE", "false")
    get_settings.cache_clear()

    app = build_app(StubNavidrome(fail=True), dev_mode=False)
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    try:
        response = await client.get("/api/v1/tma/cover-art", params={"id": "al-12"})
    finally:
        await client.aclose()
        get_settings.cache_clear()

    assert response.status_code == 502


@pytest.mark.asyncio
async def test_search_library_returns_three_groups(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/search-library",
        params={"q": "radiohead"},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["artists"][0]["name"] == "Radiohead"
    assert body["albums"][0]["name"] == "OK Computer"
    assert body["songs"][0] == {
        "id": "101",
        "title": "Airbag",
        "track_number": None,
        "duration_ms": 284_000,
        "suffix": None,
        "bit_rate": None,
        "size_bytes": None,
        "disc_number": None,
        "format": None,
        "artist": "Radiohead",
        "artist_id": "54",
        "album": "OK Computer",
        "album_id": "12",
    }


@pytest.mark.asyncio
async def test_search_library_without_header_returns_401(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/search-library", params={"q": "radiohead"}
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_search_library_missing_q_returns_422(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/search-library", headers=auth_headers()
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_request_detail_never_exposes_filesystem_paths(db_env: DbEnv) -> None:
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
    track = response.json()["tracks"][0]
    assert "file_path" not in track
    assert "lyrics_file_path" not in track
    assert "/music/" not in response.text


@pytest.mark.asyncio
async def test_search_library_rejects_an_overlong_query(env: Env) -> None:
    response = await env.client.get(
        "/api/v1/tma/search-library", params={"q": "x" * 201}, headers=auth_headers()
    )

    assert response.status_code == 422
