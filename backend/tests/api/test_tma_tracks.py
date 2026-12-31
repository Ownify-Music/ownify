"""``GET /tma/tracks/{id}``: the answer and its refusals."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.deps import (
    get_library_lookup,
    get_library_service,
    get_lyrics_editor,
    get_session_factory,
    get_similar_tracks,
    get_singalong,
    get_track_page_service,
    get_trim_service,
    verify_tma_user,
)
from app.api.v1.router import router
from app.core.errors import ExternalServiceError
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.db.models import Base, Request
from app.library.lookup import OwnedTrack
from app.library.service import SongFacts
from app.lyrics.lyrics_editor import LyricsEditError
from app.singalong.service import Offer


class _Service:
    error: Exception | None = None

    async def find(self, song_id: str, telegram_user_id: int | None = None) -> Any:
        if self.error is not None:
            raise self.error
        return SimpleNamespace(id=song_id, row=None, user=telegram_user_id)

    async def describe(self, found: Any) -> dict[str, Any]:
        assert found.user == 7
        return {"id": found.id, "title": "First", "sound": {"state": "unknown"}}

    async def lyrics(self, _song_id: str) -> dict[str, Any]:
        if self.error is not None:
            raise self.error
        line = {"time_ms": None, "text": "La", "translation": None, "index": 0}
        return {"status": "untranslated", "kind": "plain", "lines": [line]}


class _Singalong:
    async def offer(self, _row: Any, _user: int) -> Any:
        return Offer(words=True, instrumental=False, may_remove=True)


class _Trims:
    async def offer(self, row: Any, telegram_user_id: int) -> dict[str, int]:
        assert (row, telegram_user_id) == (None, 7)
        return {"track_id": 3, "trailing_ms": 9000}


@pytest.fixture
def app() -> FastAPI:
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(id=7, first_name="A")
    app.dependency_overrides[get_trim_service] = _Trims
    app.dependency_overrides[get_singalong] = _Singalong
    return app


async def _get(app: FastAPI, service: _Service, tail: str = "") -> httpx.Response:
    app.dependency_overrides[get_track_page_service] = lambda: service
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        return await client.get(f"/api/v1/tma/tracks/s1{tail}")


async def test_the_page_of_a_track(app: FastAPI) -> None:
    body = (await _get(app, _Service())).json()
    assert body["trim"] == {"track_id": 3, "leading_ms": None, "trailing_ms": 9000}
    assert body["singalong"] == {
        "words": True, "instrumental": False, "may_remove": True,
    }  # fmt: skip
    assert (body["id"], body["sound"]["state"], body["lossy"]) == (
        "s1",
        "unknown",
        False,
    )


async def test_the_lyrics_of_a_track(app: FastAPI) -> None:
    body = (await _get(app, _Service(), "/lyrics")).json()
    assert (body["status"], body["kind"]) == ("untranslated", "plain")
    assert [line["text"] for line in body["lines"]] == ["La"]


@pytest.mark.parametrize("tail", ["", "/lyrics"])
@pytest.mark.parametrize(
    ("details", "status", "code"),
    [
        ({"subsonic_code": 70}, 404, "library_item_not_found"),
        ({"subsonic_code": 40}, 502, "navidrome_unavailable"),
        (None, 502, "navidrome_unavailable"),
    ],
)
async def test_refusals(
    app: FastAPI, details: Any, status: int, code: str, tail: str
) -> None:
    service = _Service()
    service.error = ExternalServiceError("navidrome getSong", details=details)
    answer = await _get(app, service, tail)
    assert (answer.status_code, answer.json()["code"]) == (status, code)


async def test_similar_tracks_say_where_they_are(app: FastAPI, tmp_path: Any) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'similar.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        for user, title in [(7, "Queued"), (8, "Of another user"), (7, "Owned")]:
            session.add(
                Request(
                    id=f"r-{title}",
                    telegram_user_id=user,
                    source_type="link",
                    status="queued",
                    request_type="track",
                    artist_name="A",
                    track_title=title,
                )
            )
        await session.commit()

    class Library:
        async def get_song_facts(self, _song_id: str) -> SongFacts:
            return SongFacts({"artist": "A", "title": "First"}, None, "rec", None)

    class Similar:
        async def of(self, track: Any) -> Any:
            assert track == ("A", "First", "rec")
            titles = ["Owned", "Queued", "Of another user"]
            return "ready", [
                {"artist": "A", "title": title, "cover_url": None} for title in titles
            ]

    class Lookup:
        async def find_songs(self, pairs: Any) -> Any:
            return [OwnedTrack("s9", "al9") if p[1] == "Owned" else None for p in pairs]

    app.dependency_overrides |= {
        get_library_service: Library,
        get_similar_tracks: Similar,
        get_library_lookup: Lookup,
        get_session_factory: lambda: factory,
    }
    body = (await _get(app, _Service(), "/similar")).json()
    assert body["state"] == "ready"
    assert [
        (item["song_id"], item["album_id"], item["request_id"])
        for item in body["items"]
    ] == [("s9", "al9", None), (None, None, "r-Queued"), (None, None, None)]
    await engine.dispose()


class _Editor:
    def __init__(self, error: Exception | None) -> None:
        self.error = error
        self.edits: list[tuple[object, ...]] = []

    async def edit_line(self, *edit: object) -> None:
        self.edits.append(edit)
        if self.error:
            raise self.error


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (None, 200, None),
        (LyricsEditError(LyricsEditError.CHANGED, "x"), 409, "lyrics_changed"),
        (LyricsEditError(LyricsEditError.BUSY, "x"), 409, "lyrics_busy"),
        (LyricsEditError(LyricsEditError.INVALID, "x"), 422, "invalid_line"),
        (PermissionError("x"), 500, "lyrics_not_written"),
    ],
)
async def test_a_line_is_corrected(
    app: FastAPI, error: Exception | None, status: int, code: str | None
) -> None:
    service, editor = _Service(), _Editor(error)
    row = SimpleNamespace(lyrics_file_path="/music/1.lrc")

    async def find(_song_id: str) -> Any:
        return SimpleNamespace(row=row)

    service.find = find  # type: ignore[attr-defined]
    app.dependency_overrides[get_track_page_service] = lambda: service
    app.dependency_overrides[get_lyrics_editor] = lambda: editor
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        body = {"version": "v", "index": 2, "text": "Hi", "translation": "Привет"}
        answer = await client.patch("/api/v1/tma/tracks/s1/lyrics", json=body)
        assert (answer.status_code, answer.json().get("code")) == (status, code)
        assert editor.edits == [(row, 2, "Hi", "Привет", "v")]
        row.lyrics_file_path = ""
        answer = await client.patch("/api/v1/tma/tracks/s1/lyrics", json=body)
        assert answer.json()["code"] == "lyrics_not_found"
