"""What a client is shown about an artist, and when the databases are asked."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.artists.test_identity import KINO, MusicBrainz

import app.db.models  # noqa: F401
from app.api.deps import verify_tma_user
from app.api.v1.router import router as v1_router
from app.artists.library_index import LibraryIndex
from app.artists.profile import ArtistService
from app.artists.similar import read_similar
from app.config import Settings, get_settings
from app.core.errors import ExternalServiceError
from app.core.musicbrainz_client import MusicBrainzClient, RequestLimiter
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.base import Base

SPLIN = "0783b768-6719-450b-a7e1-7e891da17af3"
TOKEN = "artists-token"


class Web:
    """MusicBrainz, Wikidata, Wikipedia and ListenBrainz."""

    def __init__(self) -> None:
        self.mb = MusicBrainz()
        self.articles = {"ru": "«Кино» — советская рок-группа.", "en": "Kino was…"}
        self.wikidata: str | None = "Q1"
        self.similar = [("Сплин", SPLIN), ("ДДТ", "d" * 8), ("Кино", KINO)]
        self.down: set[str] = set()
        self.hosts: list[str] = []
        self.gate: asyncio.Event | None = None

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host
        self.hosts.append(host)
        if self.gate is not None:
            await self.gate.wait()
        if host in self.down:
            return httpx.Response(500)
        if host == "musicbrainz.org":
            if "inc" in request.url.params and "/artist/" in request.url.path:
                return httpx.Response(200, json=self._artist())
            return self.mb(request)
        if host == "www.wikidata.org":
            site = request.url.params["sitefilter"]
            known = site.removesuffix("wiki") in self.articles
            links = {site: {"title": "Кино (группа)"}} if known else {}
            return httpx.Response(200, json={"entities": {"Q1": {"sitelinks": links}}})
        if host.endswith("wikipedia.org"):
            language = host.split(".")[0]
            page = {
                "extract": self.articles[language],
                "canonicalurl": f"https://{host}/wiki/X",
            }
            return httpx.Response(200, json={"query": {"pages": [page]}})
        if host == "labs.api.listenbrainz.org":
            found = [{"name": n, "artist_mbid": m} for n, m in self.similar]
            return httpx.Response(200, json=found)
        radio = {
            m: [{"similar_artist_mbid": m, "similar_artist_name": n}] * 2
            for n, m in self.similar
        }
        return httpx.Response(200, json=radio)

    def _artist(self) -> dict[str, Any]:
        links = [{"url": {"resource": "https://music.example/artist/1"}}]
        if self.wikidata:
            url = f"https://www.wikidata.org/wiki/{self.wikidata}"
            links.append({"url": {"resource": url}})
        return {
            "id": KINO,
            "name": "Кино",
            "country": "RU",
            "genres": [
                {"name": "rock", "count": 2},
                {"name": "post-punk", "count": 5},
                {"name": "noise", "count": 0},
            ],
            "relations": links,
        }


class Navidrome:
    def __init__(self) -> None:
        self.down = False
        self.reads = 0

    async def get_artists(self) -> dict[str, Any]:
        self.reads += 1
        if self.down:
            raise ExternalServiceError("down")
        artists = [
            {"id": "a1", "name": "Кино", "albumCount": 7},
            {"id": "a2", "name": "Splin", "albumCount": 1},
        ]
        return {"index": [{"name": "К", "artist": artists}]}

    async def get_artist(self, artist_id: str) -> dict[str, Any]:
        if self.down:
            raise ExternalServiceError("down")
        album = {"name": "The Best Of"}
        return {"id": artist_id, "name": "Кино", "albumCount": 7, "album": [album]}


class Env:
    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self.factory = factory
        self.web = Web()
        self.navidrome = Navidrome()
        self.now = datetime(2026, 12, 24, tzinfo=UTC)
        self.http = httpx.AsyncClient(transport=httpx.MockTransport(self.web))
        self.service = self.make(Settings())

    def make(self, settings: Settings, wait: float = 5.0) -> ArtistService:
        return ArtistService(
            settings,
            self.factory,
            self.http,
            MusicBrainzClient(self.http, limiter=RequestLimiter(0)),
            self.navidrome,
            clock=lambda: self.now,
            wait_seconds=wait,
        )

    async def ask(self, name: str = "Кино", locale: str = "ru") -> dict[str, Any]:
        return await self.service.profile(await self.service.by_name(name), locale)


@pytest.fixture()
async def env(tmp_path: Path) -> AsyncIterator[Env]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'artists.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    env = Env(async_sessionmaker(engine, expire_on_commit=False))
    yield env
    await env.service.stop()
    await env.http.aclose()
    await engine.dispose()


async def test_a_full_profile_is_read_once(env: Env) -> None:
    profile = await env.ask()

    assert profile["state"] == "ready"
    assert (profile["mbid"], profile["library_id"]) == (KINO, "a1")
    assert profile["albums_in_library"] == 7
    assert profile["genres"] == ["post-punk", "rock"]
    assert profile["biography"] == {
        "text": env.web.articles["ru"],
        "language": "ru",
        "url": "https://ru.wikipedia.org/wiki/X",
        "license": "CC BY-SA 4.0",
    }
    # the library's artist first, whatever script its name is in; not itself
    assert profile["similar"] == [
        {"name": "Сплин", "mbid": SPLIN, "library_id": "a2"},
        {"name": "ДДТ", "mbid": "d" * 8, "library_id": None},
    ]
    asked = len(env.web.hosts)
    assert await env.ask() == profile
    assert len(env.web.hosts) == asked
    async with env.factory() as session:
        artist = await repository.get_artist(session, KINO)
    assert artist.links[0] == "https://music.example/artist/1"


async def test_another_language_reads_only_its_article(env: Env) -> None:
    await env.ask()
    env.web.hosts.clear()
    env.web.articles["ja"] = "キノー"
    assert (await env.ask(locale="ja"))["biography"]["language"] == "ja"
    assert env.web.hosts == ["www.wikidata.org", "ja.wikipedia.org"]


async def test_a_language_without_an_article_gets_the_english_one(env: Env) -> None:
    profile = await env.ask(locale="pt-BR")
    assert profile["biography"]["language"] == "en"
    env.web.hosts.clear()
    assert (await env.ask(locale="pt-BR"))["biography"]["language"] == "en"
    assert env.web.hosts == []


async def test_no_wikidata_means_no_biography(env: Env) -> None:
    env.web.wikidata = None
    profile = await env.ask()
    assert profile["state"] == "ready" and profile["biography"] is None
    assert "www.wikidata.org" not in env.web.hosts


async def test_a_slow_first_answer_is_pending(env: Env) -> None:
    env.service = env.make(Settings(), wait=0.05)
    env.web.gate = asyncio.Event()
    profile = await env.ask()
    assert profile["state"] == "pending"
    assert (profile["name"], profile["library_id"]) == ("Кино", "a1")

    again = asyncio.create_task(env.ask())
    env.web.gate.set()
    await again
    for _ in range(50):
        if (await env.ask())["state"] == "ready":
            break
        await asyncio.sleep(0.02)
    assert (await env.ask())["state"] == "ready"
    # both callers waited for one task
    assert env.web.mb.calls.count("/artist") == 1


async def test_old_data_is_shown_and_replaced_in_the_background(env: Env) -> None:
    await env.ask()
    env.now += timedelta(days=31)
    env.web.articles["ru"] = "Новый текст."
    env.web.gate = asyncio.Event()
    profile = await env.ask()
    assert profile["state"] == "ready"
    assert "советская" in profile["biography"]["text"]
    env.web.gate.set()
    await asyncio.gather(*env.service._running.values())
    assert (await env.ask())["biography"]["text"] == "Новый текст."


async def test_a_failing_source_leaves_only_its_part_empty(env: Env) -> None:
    env.web.down = {"ru.wikipedia.org"}
    profile = await env.ask()
    assert profile["state"] == "ready"
    assert profile["biography"] is None and profile["genres"]
    env.web.hosts.clear()
    env.web.down = set()
    await env.ask()
    assert env.web.hosts == []  # left alone for a while
    env.now += timedelta(minutes=11)
    assert (await env.ask())["biography"]["language"] == "ru"


async def test_musicbrainz_down_is_not_remembered_as_unknown(env: Env) -> None:
    env.web.down = {"musicbrainz.org"}
    assert (await env.ask())["state"] == "unknown"
    env.web.down = set()
    env.now += timedelta(minutes=11)
    assert (await env.ask())["state"] == "ready"


async def test_an_unknown_artist_shows_the_library_only(env: Env) -> None:
    profile = await env.ask("Splin")
    assert profile["state"] == "unknown"
    assert (profile["library_id"], profile["mbid"]) == ("a2", None)
    env.web.hosts.clear()
    assert (await env.ask("Splin"))["state"] == "unknown"
    assert env.web.hosts == []


async def test_two_questions_about_one_artist_share_the_search(env: Env) -> None:
    query = await env.service.by_name("Кино")
    found = await asyncio.gather(
        env.service.mbid_of(query), env.service.mbid_of(query), env.ask()
    )

    assert found[:2] == [KINO, KINO]
    assert env.web.mb.calls.count("/artist") == 1
    off = env.make(Settings(artist_info_enabled=False))
    assert await off.mbid_of(query) is None


async def test_who_gets_an_artist_card(env: Env) -> None:
    assert await env.service.has_page("Кино")  # not looked up yet
    assert not await env.service.has_page("Various Artists")
    assert not await env.service.has_page(None)
    await env.ask()
    await env.ask("Splin")
    assert await env.service.has_page("Кино")
    assert not await env.service.has_page("Splin")
    env.service = env.make(Settings(ARTIST_INFO_ENABLED=False))
    assert not await env.service.has_page("Кино")


async def test_nothing_is_sent_when_switched_off(env: Env) -> None:
    env.service = env.make(Settings(ARTIST_INFO_ENABLED=False))
    env.service.remember("Кино")
    profile = await env.ask()
    assert (profile["state"], profile["albums_in_library"]) == ("disabled", 7)
    assert env.web.hosts == [] and env.service._imported.empty()


async def test_an_imported_artist_is_read_in_the_background(env: Env) -> None:
    async with env.factory() as session:
        await repository.save_artist_name(
            session, "кино", name="Кино", mbid=None, checked_at=env.now.isoformat()
        )
    env.service.remember("Various Artists")
    env.service.remember("Кино", "The Best Of")
    queue = asyncio.create_task(env.service.run())
    for _ in range(100):
        await asyncio.sleep(0.02)
        async with env.factory() as session:
            artist = await repository.get_artist(session, KINO)
        if artist is not None and artist.similar_at:
            break
    queue.cancel()
    await asyncio.wait({queue}, timeout=5)
    assert queue.cancelled()
    assert artist is not None and artist.genres == ["post-punk", "rock"]


async def test_similar_artists_fall_back_to_the_radio(env: Env) -> None:
    env.web.down = {"labs.api.listenbrainz.org"}
    found = await read_similar(env.service.api, KINO, "any")
    assert [item["name"] for item in found] == ["Сплин", "ДДТ"]


async def test_the_library_index_survives_navidrome(env: Env) -> None:
    now = [0.0]
    index = LibraryIndex(env.navidrome, clock=lambda: now[0])
    assert (await index.by_name("Kino")).id == "a1"
    env.navidrome.down = True
    now[0] = 400.0
    assert (await index.by_name("Кино")).id == "a1"
    assert await index.by_name("Nobody") is None
    assert await index.albums("a1") == []


# ─── Endpoints ────────────────────────────────────────────────────────────────


@pytest.fixture()
async def client(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[httpx.AsyncClient]:
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "1,2,5,7,8,123,999")
    get_settings.cache_clear()
    api = FastAPI()
    register_problem_handlers(api)
    api.include_router(v1_router)
    api.state.session_factory = env.factory
    api.state.navidrome_client = env.navidrome
    api.state.artist_service = env.service
    api.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=7, first_name="A", language_code="ru"
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api),
        base_url="http://test/api/v1",
        headers={"X-Internal-Token": TOKEN},
    ) as http:
        yield http
    get_settings.cache_clear()


async def _request(env: Env, artist: str | None) -> str:
    async with env.factory() as session:
        row = await repository.create_request(session, 7, "text", text_query="x")
        if artist:
            await repository.update_request_resolution(
                session, row.id, artist, "The Best Of"
            )
        return row.id


async def test_the_bot_asks_by_name_id_and_request(
    env: Env, client: httpx.AsyncClient
) -> None:
    request_id = await _request(env, "Кино")
    for query in ({"name": "Кино"}, {"mbid": KINO}, {"request_id": request_id}):
        response = await client.get("/artists", params={"telegram_user_id": 7, **query})
        assert response.status_code == 200, response.text
        body = response.json()
        assert (body["state"], body["name"], body["library_id"]) == (
            "ready",
            "Кино",
            "a1",
        )


async def test_refusals(env: Env, client: httpx.AsyncClient) -> None:
    async def code(**params: Any) -> tuple[int, str]:
        response = await client.get("/artists", params=params)
        return response.status_code, response.json()["code"]

    request_id = await _request(env, "Кино")
    nameless = await _request(env, None)
    assert await code(telegram_user_id=7) == (404, "artist_not_found")
    assert await code(telegram_user_id=7, mbid="x") == (404, "artist_not_found")
    assert await code(telegram_user_id=7, name="VA") == (404, "artist_not_found")
    assert await code(telegram_user_id=7, request_id="x") == (404, "request_not_found")
    assert await code(telegram_user_id=7, request_id=nameless) == (
        404,
        "artist_not_found",
    )
    assert await code(telegram_user_id=8, request_id=request_id) == (403, "not_owner")


async def test_the_page_of_a_library_artist(
    env: Env, client: httpx.AsyncClient
) -> None:
    body = (await client.get("/tma/artists/a1/about")).json()
    assert body["state"] == "ready" and body["similar"][0]["library_id"] == "a2"
    env.navidrome.down = True
    response = await client.get("/tma/artists/a1/about")
    assert (response.status_code, response.json()["code"]) == (
        502,
        "navidrome_unavailable",
    )
