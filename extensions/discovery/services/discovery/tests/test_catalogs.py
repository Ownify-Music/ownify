from __future__ import annotations

import httpx
import pytest
from tests.conftest import World, recording, track

from app.catalogs import (
    CatalogError,
    DeezerCatalog,
    ItunesCatalog,
    preview_address,
)

pytestmark = pytest.mark.asyncio


def _http(world: World) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(world.answer))


async def test_deezer_confirms_a_track(world: World) -> None:
    world.deezer = {
        "Radiohead Airbag": recording("deezer_search_airbag"),
        "/track/138539971": recording("deezer_track"),
    }
    deezer = DeezerCatalog(_http(world))

    found = await deezer.find("Radiohead", "Airbag")

    assert found is not None
    assert (found.artist, found.title, found.album) == (
        "Radiohead",
        "Airbag",
        "OK Computer",
    )
    assert found.source_id == "138539971"
    assert found.link == "https://www.deezer.com/track/138539971"
    assert found.cover and found.cover.startswith("https://")
    assert found.year is None
    assert (await deezer.complete(found)).year == 1997


async def test_names_in_the_other_script_are_found(world: World) -> None:
    world.deezer = {
        "Мумий Тролль Утекай": recording("deezer_search_mumiy"),
        "Кино Звезда по имени Солнце": recording("deezer_search_kino"),
    }
    world.itunes = {"Кино Звезда по имени Солнце": recording("itunes_search_kino")}

    troll = await DeezerCatalog(_http(world)).find("Мумий Тролль", "Утекай")
    kino = await ItunesCatalog(_http(world)).find("Кино", "Звезда по имени Солнце")

    # not the first hit, "Utekaj" of a compilation
    assert troll and (troll.artist, troll.title) == ("Mumiy Troll", "Утекай")
    assert kino and (kino.artist, kino.year) == ("Kino", 1988)
    assert kino.cover and "300x300" in kino.cover


async def test_an_invented_track_is_not_found(world: World) -> None:
    query = "Totally Invented Band Song Nobody Wrote 1987"
    world.deezer = {query: recording("deezer_search_nothing")}
    world.itunes = {query: recording("itunes_search_nothing")}
    names = ("Totally Invented Band", "Song Nobody Wrote 1987")

    assert await DeezerCatalog(_http(world)).find(*names) is None
    assert await ItunesCatalog(_http(world)).find(*names) is None


async def test_the_studio_version_is_taken_and_not_a_mix(world: World) -> None:
    world.deezer = {"Daft Punk One More Time": recording("deezer_search_daft")}

    found = await DeezerCatalog(_http(world)).find("Daft Punk", "One More Time")

    assert found and found.album == "Discovery"


async def test_over_the_quota_is_no_answer(world: World) -> None:
    quota = {"error": {"type": "Exception", "message": "Quota limit", "code": 4}}
    world.deezer = {"A B": quota}

    with pytest.raises(CatalogError):
        await DeezerCatalog(_http(world)).find("A", "B")


async def test_itunes_is_asked_slowly(world: World) -> None:
    now, waits = [100.0], []

    async def sleep(seconds: float) -> None:
        waits.append(seconds)
        now[0] += seconds

    itunes = ItunesCatalog(_http(world), clock=lambda: now[0], sleep=sleep)
    for _ in range(3):
        await itunes.find("A", "B")

    assert waits == [3.0, 3.0]


async def test_a_preview_is_asked_from_its_catalog(world: World) -> None:
    world.deezer = {"/track/138539971": recording("deezer_track")}
    world.itunes = {"1097861769": recording("itunes_lookup")}
    both = [DeezerCatalog(_http(world)), ItunesCatalog(_http(world))]

    deezer = await preview_address(both, "deezer", "138539971")
    itunes = await preview_address(both, "itunes", "1097861769")

    assert deezer and "dzcdn.net" in deezer
    assert itunes and "itunes.apple.com" in itunes
    assert await preview_address(both, "deezer", "1") is None
    assert await preview_address(both, "deezer", "../user/me") is None
    assert await preview_address(both, "elsewhere", "1") is None


async def test_a_preview_one_catalog_lacks_comes_from_the_other(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.catalogs._ITUNES_PAUSE", 0.0)
    world.deezer = {"/track/7": {**track("Radiohead", "Airbag", 7), "preview": ""}}
    world.itunes = {
        "Radiohead Airbag": recording("itunes_search_airbag"),
        "1097861769": recording("itunes_lookup"),
    }

    url = await preview_address(
        [DeezerCatalog(_http(world)), ItunesCatalog(_http(world))], "deezer", "7"
    )

    assert url and "itunes.apple.com" in url
