"""Quality of albums from their requests, and the album page joined with them."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.models import Request, Track
from app.library.album_quality import (
    AlbumQualityIndex,
    LibraryEntry,
    album_key,
    quality_class,
)
from app.library.service import LibraryService

USER = 7

Factory = async_sessionmaker[AsyncSession]


@pytest.fixture
async def factory(tmp_path: Any) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'albums.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


class _Navidrome:
    """A library of numbered albums, counting the pages it was asked for."""

    def __init__(self, albums: list[dict[str, Any]], songs: Any = ()) -> None:
        self.albums = albums
        self.songs = list(songs)
        self.pages = 0

    async def get_album_list(self, _type: str, size: int, offset: int) -> Any:
        self.pages += 1
        return {"album": self.albums[offset : offset + size]}

    async def get_album(self, album_id: str) -> Any:
        found = next(album for album in self.albums if album["id"] == album_id)
        return {**found, "song": self.songs}


def _album(number: int, artist: str = "Band", name: str | None = None) -> dict:
    return {
        "id": f"al-{number}",
        "name": name or f"Album {number}",
        "artist": artist,
        "coverArt": f"cover-{number}",
    }


async def _add(factory: Factory, artist: str, album: str, label: str, **fields: Any):
    async with factory() as session:
        row = Request(
            telegram_user_id=fields.pop("user", USER),
            source_type=fields.pop("source_type", "link"),
            status="completed",
            artist_name=artist,
            album_name=album,
            audio_quality=label,
            **fields,
        )
        session.add(row)
        await session.commit()
        return row


@pytest.mark.parametrize(
    ("label", "lossy", "expected"),
    [
        ("FLAC 24/96", False, "hires"),
        ("ALAC 24/48", False, "hires"),
        ("FLAC 16/88.2", False, "hires"),
        ("FLAC 16/44.1", False, "lossless"),
        ("FLAC", False, "lossless"),
        ("MP3 320", True, "lossy"),
        (None, False, None),
    ],
)
def test_quality_class(label: str | None, lossy: bool, expected: str | None) -> None:
    assert quality_class(label, lossy) == expected


def test_an_album_without_a_name_has_no_key() -> None:
    assert album_key("Band", None) is None
    assert album_key("The Kino", "Ёлка") == ("kino", "елка")


async def test_the_newest_album_request_speaks_for_the_album(factory: Factory) -> None:
    await _add(factory, "Band", "One", "MP3 320", lossy=True, created_at="2026-01-01")
    newest = await _add(factory, "BAND", "one", "FLAC 24/96", created_at="2026-02-01")
    song = await _add(
        factory,
        "Band",
        "One",
        "FLAC 16/44.1",
        request_type="track",
        created_at="2026-03-01",
    )

    record = (await AlbumQualityIndex(factory).albums())[("band", "one")]

    assert (record.quality, record.format) == ("hires", "FLAC 24/96")
    assert record.request_ids[0] == newest.id
    assert record.request_ids[-1] == song.id


async def test_the_index_sees_a_new_request_at_once(factory: Factory) -> None:
    index = AlbumQualityIndex(factory)
    assert await index.albums() == {}

    await _add(factory, "Band", "One", "FLAC 16/44.1")

    assert ("band", "one") in await index.albums()


async def test_a_broken_database_gives_an_empty_index() -> None:
    def broken() -> Any:
        raise RuntimeError("no database")

    assert await AlbumQualityIndex(broken).albums() == {}  # type: ignore[arg-type]


async def test_the_filter_reads_on_until_the_page_is_full(factory: Factory) -> None:
    navidrome = _Navidrome([_album(i) for i in range(1200)])
    for number in (3, 600, 1100, 1150):
        await _add(factory, "Band", f"Album {number}", "MP3 320", lossy=True)
    service = LibraryService(navidrome, AlbumQualityIndex(factory))  # type: ignore[arg-type]

    first = await service.list_albums("newest", 2, 0, "lossy")
    assert ([a["id"] for a in first], navidrome.pages) == (["al-3", "al-600"], 2)
    second = await service.list_albums("newest", 2, 2, "lossy")
    assert [a["id"] for a in second] == ["al-1100", "al-1150"]
    assert await service.list_albums("newest", 2, 4, "lossy") == []

    page = await service.list_albums("newest", 4, 0)
    assert [a["quality"] for a in page] == [None, None, None, "lossy"]


async def test_the_album_page_knows_its_request(factory: Factory) -> None:
    row = await _add(
        factory, "Band", "One", "FLAC 24/96", source_type="library", gapless_verified=1
    )
    async with factory() as session:
        session.add_all(
            [
                Track(
                    request_id=row.id,
                    title="First",
                    track_number=1,
                    codec="flac",
                    bit_depth=24,
                    sample_rate=96000,
                    lyrics_status="translated",
                    lyrics_kind="synced",
                    source_language="en",
                ),
                Track(request_id=row.id, title="Bonus", lyrics_status="not_found"),
            ]
        )
        await session.commit()
    songs = [
        {"id": "1", "title": "1st", "track": 1, "size": 10, "suffix": "flac"},
        {"id": "2", "title": "BONUS", "track": 9, "size": 5, "suffix": "mp3"},
        {"id": "3", "title": "Unknown", "track": 10, "suffix": "m4a", "bitDepth": 16},
    ]
    navidrome = _Navidrome([_album(1, name="One")], songs)
    service = LibraryService(navidrome, AlbumQualityIndex(factory))  # type: ignore[arg-type]

    album = await service.get_album("al-1", USER)

    assert (album["request_id"], album["registered_by_scan"]) == (row.id, True)
    assert (album["gapless"], album["size_bytes"]) == (True, 15)
    assert [
        (s["format"], s["lyrics_status"], s["source_language"], s["synced"])
        for s in album["songs"]
    ] == [
        ("FLAC 24/96", "translated", "en", True),
        ("MP3", "not_found", None, None),
        ("ALAC", None, None, None),
    ]
    # somebody else's request is not offered
    assert (await service.get_album("al-1", 8))["request_id"] is None


async def test_the_library_is_read_once_a_minute(factory: Factory) -> None:
    now = [0.0]
    navidrome = _Navidrome([_album(1, name="One")])
    index = AlbumQualityIndex(factory, clock=lambda: now[0])
    service = LibraryService(navidrome, index)  # type: ignore[arg-type]

    found = await service.find_album("band", "ONE")
    assert found == LibraryEntry("al-1", "cover-1")
    assert await service.find_album("Band", "Two") is None
    assert navidrome.pages == 1
    now[0] = 61
    await service.find_album("Band", "One")
    assert navidrome.pages == 2
    assert await service.find_album(None, "One") is None
