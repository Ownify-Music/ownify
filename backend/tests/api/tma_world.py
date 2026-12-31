"""The Mini App routes over a library server that is not real."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any, NamedTuple
from urllib.parse import urlencode

import httpx
from fastapi import FastAPI

from app.api.v1.router import router as v1_router
from app.core.errors import ExternalServiceError
from app.db.repository import (
    create_request,
    update_request_status,
)

BOT_TOKEN = "123456:ABC-DEF_test-token"
ALLOWED_ID = 123456789
USER = {"id": ALLOWED_ID, "first_name": "sil", "username": "sil"}
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 16


def sign(fields: dict[str, str]) -> str:
    dcs = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    return hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()


def init_data(
    user: dict | None = None,
    auth_date: int | None = None,
    hash_override: str | None = None,
) -> str:
    ts = auth_date if auth_date is not None else int(time.time())
    fields = {
        "auth_date": str(ts),
        "user": json.dumps(user if user is not None else USER, separators=(",", ":")),
    }
    signature = hash_override if hash_override is not None else sign(fields)
    return urlencode({**fields, "hash": signature})


class StubNavidrome:
    """Stub NavidromeClient returning canned Subsonic reads."""

    def __init__(self, fail: bool = False) -> None:
        self._fail = fail

    async def get_artists(self) -> dict[str, Any]:
        if self._fail:
            raise ExternalServiceError("navidrome getArtists: down")
        return {
            "index": [
                {
                    "artist": [
                        {"id": "54", "name": "Radiohead", "albumCount": 8},
                        {"id": "2", "name": "Nick Drake", "albumCount": 3},
                    ]
                }
            ]
        }

    async def get_scan_status(self) -> dict[str, Any]:
        if self._fail:
            raise ExternalServiceError("navidrome getScanStatus: down")
        return {"scanning": False, "count": 1847}

    async def get_artist(self, artist_id: str) -> dict[str, Any]:
        if self._fail:
            raise ExternalServiceError("navidrome getArtist: down")
        if artist_id != "54":
            raise ExternalServiceError("navidrome getArtist: subsonic status failed")
        return {
            "id": "54",
            "name": "Radiohead",
            "albumCount": 1,
            "coverArt": "ar-54",
            "album": [
                {
                    "id": "12",
                    "name": "OK Computer",
                    "artist": "Radiohead",
                    "artistId": "54",
                    "year": 1997,
                    "songCount": 12,
                    "duration": 2580,
                    "coverArt": "al-12",
                }
            ],
        }

    async def get_genres(self) -> list[dict[str, Any]]:
        if self._fail:
            raise ExternalServiceError("navidrome getGenres: down")
        return [{"value": "Rock", "songCount": 12, "albumCount": 1}]

    async def get_album_list(
        self, list_type: str, size: int, offset: int, genre: str | None = None
    ) -> dict[str, Any]:
        if self._fail:
            raise ExternalServiceError("navidrome getAlbumList2: down")
        if genre not in (None, "Rock"):
            return {}
        return {
            "album": [
                {
                    "id": "12",
                    "name": "OK Computer",
                    "artist": "Radiohead",
                    "artistId": "54",
                    "year": 1997,
                    "songCount": 12,
                    "duration": 2580,
                    "coverArt": "al-12",
                    "genre": "Alternative Rock",
                }
            ]
        }

    async def get_album(self, album_id: str) -> dict[str, Any]:
        if self._fail:
            raise ExternalServiceError("navidrome getAlbum: down")
        if album_id != "12":
            raise ExternalServiceError("navidrome getAlbum: subsonic status failed")
        return {
            "id": "12",
            "name": "OK Computer",
            "artist": "Radiohead",
            "artistId": "54",
            "year": 1997,
            "genre": "Alternative Rock",
            "duration": 2580,
            "songCount": 1,
            "coverArt": "al-12",
            "song": [
                {
                    "id": "101",
                    "title": "Airbag",
                    "track": 1,
                    "duration": 284,
                    "suffix": "flac",
                    "bitRate": 983,
                    "size": 35000000,
                }
            ],
        }

    async def search3(self, query: str) -> dict[str, Any]:
        if self._fail:
            raise ExternalServiceError("navidrome search3: down")
        return {
            "artist": [{"id": "54", "name": "Radiohead", "albumCount": 8}],
            "album": [
                {
                    "id": "12",
                    "name": "OK Computer",
                    "artist": "Radiohead",
                    "artistId": "54",
                    "year": 1997,
                    "coverArt": "al-12",
                }
            ],
            "song": [
                {
                    "id": "101",
                    "title": "Airbag",
                    "artist": "Radiohead",
                    "artistId": "54",
                    "album": "OK Computer",
                    "albumId": "12",
                    "duration": 284,
                }
            ],
        }

    async def get_cover_art(self, art_id: str, size: int | None = None) -> bytes:
        if self._fail:
            raise ExternalServiceError("navidrome getCoverArt: down")
        if art_id == "missing":
            raise ExternalServiceError(
                "navidrome getCoverArt failed: HTTP 404", details={"status_code": 404}
            )
        return JPEG_BYTES


class StubProcessor:
    """Stub RequestProcessor recording processed request ids."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def process_request(self, request_id: str) -> None:
        self.calls.append(request_id)


class StubPlaylistImporter:
    """Stub PlaylistImporter recording the parent ids it was asked to run."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, parent_request_id: str) -> None:
        self.calls.append(parent_request_id)


class StubReporter:
    """Stub ProgressReporter exposing canned in-memory percents."""

    def __init__(self, percents: dict[str, int] | None = None) -> None:
        self._percents = percents or {}

    def get_last_percent(self, request_id: str) -> int | None:
        return self._percents.get(request_id)


class Env(NamedTuple):
    app: FastAPI
    client: httpx.AsyncClient


class DbEnv(NamedTuple):
    app: FastAPI
    client: httpx.AsyncClient
    factory: Any


def build_app(navidrome: StubNavidrome, dev_mode: bool) -> FastAPI:
    app = FastAPI()
    app.include_router(v1_router)
    app.state.navidrome_client = navidrome
    return app


def auth_headers() -> dict[str, str]:
    return {"X-Telegram-Init-Data": init_data()}


async def make_request(
    factory: Any,
    user_id: int = ALLOWED_ID,
    status_value: str = "queued",
) -> str:
    """Insert one request row (optionally transitioned) and return its id."""
    async with factory() as session:
        row = await create_request(
            session,
            telegram_user_id=user_id,
            source_type="text",
            text_query="radiohead ok computer",
        )
        if status_value != "queued":
            await update_request_status(session, row.id, status_value)
        return row.id
