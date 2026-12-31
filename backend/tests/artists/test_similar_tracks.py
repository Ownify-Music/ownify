"""Tracks people hear together: candidates, one question, keeping."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.artists.identity import ArtistIdentifier
from app.artists.open_api import OpenApi
from app.artists.releases import ArtistReleases
from app.artists.similar_tracks import (
    EMPTY_TTL,
    MAX_PER_ARTIST,
    MAX_SIMILAR,
    RETRY_AFTER,
    TTL,
    SimilarTracksService,
    TrackQuery,
    merge,
)
from app.core.musicbrainz_client import MusicBrainzClient, RequestLimiter
from app.db import repository
from app.db.models import Base

TAGGED = "11111111-1111-4111-8111-111111111111"
POPULAR = "22222222-2222-4222-8222-222222222222"
LIVE = "33333333-3333-4333-8333-333333333333"
ARTIST = "44444444-4444-4444-8444-444444444444"
TRACK = TrackQuery("Мумий Тролль", "Утекай", TAGGED)


def _hit(artist: str, title: str, score: int, **more: Any) -> dict[str, Any]:
    """An item as ListenBrainz Labs answers it."""
    return {
        "recording_mbid": f"r-{title}",
        "recording_name": title,
        "artist_credit_name": artist,
        "artist_credit_mbids": None,
        "release_name": "A release",
        "release_mbid": "rel",
        "caa_id": 7,
        "caa_release_mbid": "caa",
        "score": score,
        "reference_mbid": POPULAR,
        **more,
    }


class Web:
    """MusicBrainz and the Labs."""

    def __init__(self) -> None:
        self.neighbours = {POPULAR: [_hit("Сплин", "Выхода нет", 90)]}
        self.questions: list[list[str]] = []
        self.searches: list[str] = []
        self.status = 200
        self.credit = "Мумий Тролль"

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if self.status != 200:
            return httpx.Response(self.status)
        if request.url.host == "musicbrainz.org":
            self.searches.append(request.url.params["query"])
            credit = [{"name": self.credit, "joinphrase": ""}]
            rows = [(TAGGED, "Утекай"), (POPULAR, "Утекай!"), (LIVE, "Утекай (live)")]
            return httpx.Response(
                200,
                json={
                    "recordings": [
                        {"id": id_, "title": title, "artist-credit": credit}
                        for id_, title in rows
                    ]
                },
            )
        [question] = json.loads(request.content)
        assert question["algorithm"] == "any"
        self.questions.append(question["recording_mbids"])
        found = [self.neighbours.get(id_, []) for id_ in question["recording_mbids"]]
        return httpx.Response(200, json=[item for items in found for item in items])


class Env:
    def __init__(self, factory: Any) -> None:
        self.web, self.factory = Web(), factory
        self.now = datetime(2026, 12, 25, tzinfo=UTC)
        self.http = httpx.AsyncClient(transport=httpx.MockTransport(self.web))
        self.service = self.make()

    def make(self, enabled: bool = True) -> SimilarTracksService:
        client = MusicBrainzClient(self.http, limiter=RequestLimiter(0))
        return SimilarTracksService(
            self.factory,
            OpenApi(self.http),
            client,
            ArtistIdentifier(
                client, ArtistReleases(client, self.factory), self.factory
            ),
            algorithm="any",
            enabled=enabled,
            clock=lambda: self.now,
        )

    async def read(self, track: TrackQuery = TRACK) -> tuple[str, list[str]]:
        """The answer once whatever is running has finished."""
        await self.service.of(track)
        for task in list(self.service._running.values()):
            await task
        state, items = await self.service.of(track)
        return state, [item["title"] for item in items]


@pytest.fixture()
async def env(tmp_path: Path) -> AsyncIterator[Env]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'similar.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    env = Env(async_sessionmaker(engine, expire_on_commit=False))
    yield env
    await env.service.stop()
    await env.http.aclose()
    await engine.dispose()


async def test_nobody_waits_and_every_recording_is_asked_at_once(env: Env) -> None:
    assert await env.service.of(TRACK) == ("pending", [])
    assert await env.read() == ("ready", ["Выхода нет"])
    # first the file's own recording, then all of that title; never the live one
    assert env.web.questions == [[TAGGED], [TAGGED, POPULAR]]
    _, [item] = await env.service.of(TRACK)
    assert item == {
        "artist": "Сплин",
        "title": "Выхода нет",
        "cover_url": "https://coverartarchive.org/release/caa/7-250.jpg",
    }


async def test_the_files_own_recording_is_enough(env: Env) -> None:
    env.web.neighbours[TAGGED] = [_hit("Кино", "Пачка сигарет", 50)]
    assert await env.read() == ("ready", ["Пачка сигарет"])
    assert env.web.searches == []


async def test_a_known_artist_is_searched_by_id(env: Env) -> None:
    env.web.credit = "Mumiy Troll"
    async with env.factory() as session:
        await repository.save_artist(session, ARTIST, name="Мумий Тролль")
        await repository.save_artist_name(
            session,
            "мумий тролль",
            name="Мумий Тролль",
            mbid=ARTIST,
            checked_at=env.now.isoformat(),
        )
    assert (await env.read())[1] == ["Выхода нет"]
    assert env.web.searches == [f'recording:"Утекай" AND arid:{ARTIST}']


async def test_an_answer_is_kept_and_refreshed_behind_the_reader(env: Env) -> None:
    await env.read()
    asked = len(env.web.questions)
    env.now += TTL - timedelta(days=1)
    assert (await env.read())[1] == ["Выхода нет"]
    assert len(env.web.questions) == asked

    env.now += timedelta(days=2)
    env.web.neighbours[POPULAR] = [_hit("ДДТ", "Осень", 9)]
    _, items = await env.service.of(TRACK)
    assert [item["title"] for item in items] == ["Выхода нет"]
    assert (await env.read())[1] == ["Осень"]


async def test_no_neighbours_are_remembered_for_a_shorter_time(env: Env) -> None:
    env.web.neighbours = {}
    assert await env.read() == ("ready", [])
    asked = len(env.web.questions)
    env.now += EMPTY_TTL + timedelta(days=1)
    await env.read()
    assert len(env.web.questions) > asked


async def test_a_failure_is_told_and_not_repeated_at_once(env: Env) -> None:
    env.web.status = 500
    assert await env.read() == ("failed", [])
    env.web.status = 200
    assert await env.service.of(TRACK) == ("failed", [])
    env.now += RETRY_AFTER
    assert await env.read() == ("ready", ["Выхода нет"])


async def test_switched_off_or_nothing_to_ask_about(env: Env) -> None:
    assert await env.make(enabled=False).of(TRACK) == ("off", [])
    nobody = TrackQuery("Various Artists", "Song")
    assert await env.service.of(nobody) == ("ready", [])
    assert await env.service.of(TrackQuery("Кино", "")) == ("ready", [])
    assert env.web.questions == []


def test_merging() -> None:
    found = [
        _hit("Кино", "Ночь", 5),
        _hit("Кино", "Ночь - Remastered 2011", 50, caa_id=None),
        _hit("Мумий Тролль", "Утекай (Live)", 99),
        _hit("Mumiy Troll", "Utekay - 1997", 98),
        _hit("", "Nobody", 97),
        _hit("ДДТ & Друзья", "Вместе", 40),
        *[_hit("ДДТ", f"Песня {n}", 30 - n) for n in range(6)],
        *[_hit(f"Artist {n}", "Song", 20 - n) for n in range(40)],
    ]
    songs = merge(found, ("Мумий Тролль", "Утекай"))
    assert songs[0]["title"] == "Ночь - Remastered 2011"
    assert songs[0]["cover"] is None
    assert len(songs) == MAX_SIMILAR
    assert sum("ДДТ" in song["artist"] for song in songs) == MAX_PER_ARTIST
    assert not any("Тролль" in song["artist"] for song in songs)
    assert not any("Troll" in song["artist"] for song in songs)
