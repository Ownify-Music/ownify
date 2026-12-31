"""Which MusicBrainz artist a library artist is, and what they released."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.db.models  # noqa: F401
from app.artists.identity import VARIOUS_ARTISTS, ArtistIdentifier
from app.artists.releases import ArtistReleases, group_editions, release_type
from app.core.errors import ExternalServiceError
from app.core.musicbrainz_client import MusicBrainzClient, RequestLimiter
from app.db import repository
from app.db.base import Base

RECORDED = json.loads(
    (Path(__file__).parent / "recordings" / "musicbrainz.json").read_text("utf-8")
)
KINO = "064db6e8-fdfb-4acb-a327-fc2de75b37de"
MOLCHAT = "11bcbbf4-1252-496a-b747-06942f3d76db"


def _id(number: int) -> str:
    return f"00000000-0000-0000-0000-{number:012d}"


def _artist(number: int, name: str, score: int = 100, **extra: Any) -> dict[str, Any]:
    return {"id": _id(number), "name": name, "score": score, **extra}


class MusicBrainz:
    """The search, release-group and artist answers of a test."""

    def __init__(self) -> None:
        self.artists: dict[str, list[dict[str, Any]]] = dict(RECORDED["artists"])
        self.releases: dict[str, list[str]] = {}
        self.calls: list[str] = []
        self.editions: list[dict[str, Any]] = []
        self.down = False

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request.url.path.removeprefix("/ws/2"))
        if self.down:
            return httpx.Response(500)
        params = request.url.params
        if request.url.path.endswith("/release-group"):
            return httpx.Response(200, json=self._groups(params["artist"]))
        if request.url.path.endswith("/release"):
            assert f"arid:{KINO}" in params["query"]
            return httpx.Response(200, json={"releases": self.editions})
        if request.url.path.endswith("/artist"):
            name = params["query"].split('"')[1]
            return httpx.Response(200, json={"artists": self.artists.get(name, [])})
        mbid = request.url.path.rsplit("/", 1)[-1]
        known = [a for found in self.artists.values() for a in found]
        match = next((a for a in known if a["id"] == mbid), None)
        return httpx.Response(200, json=match) if match else httpx.Response(404)

    def _groups(self, mbid: str) -> dict[str, Any]:
        if mbid in RECORDED["releases"]:
            return RECORDED["releases"][mbid]
        titles = self.releases.get(mbid, [])
        groups = [
            {"id": f"{mbid[:8]}-{i}", "title": t, "primary-type": "Album"}
            for i, t in enumerate(titles)
        ]
        return {"release-group-count": len(groups), "release-groups": groups}


class Env:
    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self.factory = factory
        self.mb = MusicBrainz()
        self.now = datetime(2026, 12, 24, tzinfo=UTC)
        clock: Callable[[], datetime] = lambda: self.now  # noqa: E731
        client = MusicBrainzClient(
            httpx.AsyncClient(transport=httpx.MockTransport(self.mb)),
            limiter=RequestLimiter(0),
        )
        self.releases = ArtistReleases(client, factory, clock=clock)
        self.identifier = ArtistIdentifier(client, self.releases, factory, clock=clock)


@pytest.fixture()
async def env() -> AsyncIterator[Env]:
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield Env(async_sessionmaker(engine, expire_on_commit=False))
    await engine.dispose()


async def test_a_name_with_a_known_album_is_found_and_remembered(env: Env) -> None:
    assert await env.identifier.identify("Кино", ["The Best Of"]) == KINO
    calls = len(env.mb.calls)

    assert await env.identifier.identify("КИНО", ["anything"]) == KINO
    assert len(env.mb.calls) == calls
    async with env.factory() as session:
        artist = await repository.get_artist(session, KINO)
    assert (artist.name, artist.country) == ("Кино", "RU")
    # the releases read for the comparison are kept
    assert len(await env.releases.of_artist(KINO)) == 15
    assert len(env.mb.calls) == calls


async def test_the_release_group_of_an_edition(env: Env) -> None:
    env.mb.editions = [
        {"title": "Группа крови (live)", "release-group": {"id": "g-live"}},
        {"title": "Группа Крови", "release-group": {"id": "g-1"}},
    ]

    # the search answers with whatever is close
    assert await env.releases.group_of(KINO, "Группа крови") == "g-1"
    assert await env.releases.group_of(KINO, "Звезда") is None


async def test_the_other_script_is_the_same_artist(env: Env) -> None:
    found = await env.identifier.identify("Molchat Doma", ["Monument (Deluxe)"])
    assert found == MOLCHAT


async def test_of_homonyms_the_one_with_the_albums_wins(env: Env) -> None:
    env.mb.artists["Nirvana"] = [
        _artist(1, "Nirvana"),
        _artist(2, "Nirvana", 80, disambiguation="60s"),
        _artist(3, "Nirvana Tribute", 95),
    ]
    env.mb.releases = {_id(1): ["Nevermind"], _id(2): ["Dedicated to Markos III"]}
    found = await env.identifier.identify("Nirvana", ["Dedicated to Markos III"])
    assert found == _id(2)


@pytest.mark.parametrize(
    ("releases", "albums"),
    [
        ({_id(1): ["Live"], _id(2): ["Live"]}, ["Live"]),  # a tie
        ({_id(1): ["Other"]}, ["Mine"]),  # nothing in common
        ({}, []),  # two of one name and nothing to compare
    ],
)
async def test_no_certain_answer_is_unknown(
    env: Env, releases: dict[str, list[str]], albums: list[str]
) -> None:
    env.mb.artists["Twin"] = [_artist(1, "Twin"), _artist(2, "Twin", 98)]
    env.mb.releases = releases
    assert await env.identifier.identify("Twin", albums) is None
    assert await env.identifier.known("Twin") == (True, None)


async def test_a_unique_name_needs_no_album(env: Env) -> None:
    env.mb.artists["Solo"] = [_artist(1, "Solo"), _artist(2, "Solo Band", 95)]
    assert await env.identifier.identify("Solo") == _id(1)


async def test_unknown_is_asked_again_after_a_week_or_on_a_new_album(env: Env) -> None:
    assert await env.identifier.identify("Nobody", ["A"]) is None
    env.mb.artists["Nobody"] = [_artist(1, "Nobody")]
    env.mb.releases = {_id(1): ["B"]}
    assert await env.identifier.identify("Nobody", ["B"]) is None

    async with env.factory() as session:
        await repository.forget_unknown_artist(session, "nobody")
    assert await env.identifier.identify("Nobody", ["B"]) == _id(1)

    env.mb.artists["Later"] = [_artist(2, "Later")]
    env.mb.releases[_id(2)] = ["B"]
    assert await env.identifier.identify("Later", ["A"]) is None
    env.now += timedelta(days=8)
    assert await env.identifier.identify("Later", ["B"]) == _id(2)


async def test_an_id_in_the_files_is_believed(env: Env) -> None:
    env.mb.artists["x"] = [_artist(7, "Real Name")]
    found = await env.identifier.identify("Kino", ["A"], tagged_id=_id(7))
    assert found == _id(7)
    assert env.mb.calls == [f"/artist/{_id(7)}"]


async def test_various_artists_are_nobody(env: Env) -> None:
    assert await env.identifier.identify("Various Artists", ["A"]) is None
    assert env.mb.calls == []
    env.mb.artists["Compilers"] = [
        {"id": VARIOUS_ARTISTS, "name": "Compilers", "score": 100}
    ]
    assert await env.identifier.identify("Compilers") is None


async def test_a_failure_is_not_remembered(env: Env) -> None:
    env.mb.down = True
    with pytest.raises(ExternalServiceError):
        await env.identifier.identify("Кино", ["The Best Of"])
    env.mb.down = False
    assert await env.identifier.identify("Кино", ["The Best Of"]) == KINO


async def test_stale_releases_are_read_again_or_kept(env: Env) -> None:
    await env.identifier.identify("Кино", ["The Best Of"])
    env.now += timedelta(days=8)
    env.mb.down = True
    assert len(await env.releases.of_artist(KINO)) == 15
    env.mb.down = False
    calls = len(env.mb.calls)
    await env.releases.of_artist(KINO)
    await env.releases.of_artist(KINO)
    assert len(env.mb.calls) == calls + 1
    with pytest.raises(ExternalServiceError):
        env.mb.down = True
        await env.releases.of_artist(_id(9))


def test_release_types() -> None:
    assert release_type("Album", ["Compilation", "Live"]) == "live"
    assert release_type("Album", ["Mixtape/Street"]) == "album"
    assert release_type("EP", []) == "ep"
    assert release_type(None, None) == "album"


def test_editions_are_grouped_and_video_does_not_count() -> None:
    def release(number: int, title: str, date: str, *media: Any, **extra: Any) -> Any:
        return {
            "id": _id(number),
            "title": title,
            "date": date,
            "status": "Official",
            "media": [{"format": f, "track-count": n} for f, n in media],
            **extra,
        }

    editions = group_editions(
        [
            release(1, "Album", "2011", ("CD", 12), ("DVD-Video", 20)),
            release(2, "Album", "1991-09-24", ("CD", 12)),
            release(3, "Album", "2011", ("CD", 12), ("CD", 13), disambiguation="box"),
            release(4, "Album", "1990", ("CD", 12), status="Bootleg"),
            release(5, "Album", "2012", ("DVD", 5)),
        ]
    )
    assert [(e.release_id, e.tracks, e.year, e.note) for e in editions] == [
        (_id(2), 12, 1991, None),
        (_id(3), 25, 2011, "box"),
    ]
