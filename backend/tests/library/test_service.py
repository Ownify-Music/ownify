"""Unit tests for LibraryService (mocked NavidromeClient)."""

from __future__ import annotations

from typing import Any

import pytest

from app.core.errors import ExternalServiceError, OwnifyError
from app.library.catalog import reshape_artists_index
from app.library.service import LibraryService

_ARTISTS_INDEX = {
    "index": [
        {
            "name": "R",
            "artist": [
                {"id": "54", "name": "Radiohead", "albumCount": 8},
                {"id": "55", "name": "Rush", "albumCount": 21},
            ],
        }
    ]
}

_ALBUM_LIST = {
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

_ARTIST_BLOCK = {
    "id": "54",
    "name": "Radiohead",
    "albumCount": 1,
    "album": [{"id": "12", "name": "OK Computer"}],
}

_ALBUM_BLOCK = {
    "id": "12",
    "name": "OK Computer",
    "song": [{"id": "101", "title": "Airbag", "duration": 284}],
}

_SEARCH_RESULT = {
    "artist": [{"id": "54", "name": "Radiohead"}],
    "album": [],
    "song": [],
}


class FakeNavidromeClient:
    """Records calls and returns canned Subsonic payloads."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.artists_index: dict[str, Any] = _ARTISTS_INDEX
        self.artist_block: dict[str, Any] = _ARTIST_BLOCK
        self.album_list: dict[str, Any] = _ALBUM_LIST
        self.album_block: dict[str, Any] = _ALBUM_BLOCK
        self.search_result: dict[str, Any] = _SEARCH_RESULT
        self.scan_status: dict[str, Any] = {"scanning": False, "count": 1847}
        self.cover_art: bytes = b"\x89PNG-fake"

    async def get_artists(self) -> dict[str, Any]:
        self.calls.append(("get_artists", ()))
        return self.artists_index

    async def get_artist(self, artist_id: str) -> dict[str, Any]:
        self.calls.append(("get_artist", (artist_id,)))
        return self.artist_block

    async def get_album_list(
        self, list_type: str, size: int, offset: int, genre: str | None = None
    ) -> dict[str, Any]:
        asked = (list_type, size, offset, *([genre] if genre else []))
        self.calls.append(("get_album_list", asked))
        return self.album_list

    async def get_genres(self) -> list[dict[str, Any]]:
        return [
            {"value": "rock", "songCount": 12, "albumCount": 1},
            {"value": "Электроника", "songCount": 3, "albumCount": 1},
            {"value": "Post-Punk", "songCount": 5, "albumCount": 2},
            {"value": "", "songCount": 5, "albumCount": 2},
            {"value": "Left over", "songCount": 0, "albumCount": 0},
        ]

    async def get_album(self, album_id: str) -> dict[str, Any]:
        self.calls.append(("get_album", (album_id,)))
        return self.album_block

    async def search3(self, query: str) -> dict[str, Any]:
        self.calls.append(("search3", (query,)))
        return self.search_result

    async def get_cover_art(self, art_id: str, size: int | None = None) -> bytes:
        self.calls.append(("get_cover_art", (art_id, size)))
        return self.cover_art

    async def get_scan_status(self) -> dict[str, Any]:
        self.calls.append(("get_scan_status", ()))
        return self.scan_status


@pytest.fixture
def fake_client() -> FakeNavidromeClient:
    return FakeNavidromeClient()


@pytest.fixture
def service(fake_client: FakeNavidromeClient) -> LibraryService:
    return LibraryService(fake_client)


@pytest.mark.asyncio
async def test_list_artists_one_call_one_reshape(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    """``list_artists`` = one client call + the flattened DTO list."""

    artists = await service.list_artists()

    assert fake_client.calls == [("get_artists", ())]
    assert [a["id"] for a in artists] == ["54", "55"]


@pytest.mark.asyncio
async def test_get_artist_passes_id(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    """``get_artist`` forwards the id and returns the detail DTO."""

    detail = await service.get_artist("54")

    assert fake_client.calls == [("get_artist", ("54",))]
    assert detail["name"] == "Radiohead"
    assert detail["albums"][0]["id"] == "12"


@pytest.mark.asyncio
async def test_list_albums_passes_params(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    """``list_albums`` forwards type/size/offset verbatim."""

    albums = await service.list_albums("newest", 30, 60)

    assert fake_client.calls == [("get_album_list", ("newest", 30, 60))]
    assert albums[0]["duration_ms"] == 2_580_000


@pytest.mark.asyncio
async def test_get_album_passes_id(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    """``get_album`` forwards the id and returns the detail DTO."""

    detail = await service.get_album("12")

    assert fake_client.calls == [("get_album", ("12",))]
    assert detail["songs"][0]["duration_ms"] == 284_000


@pytest.mark.asyncio
async def test_search_library_strips_query(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    """The query is stripped before hitting the client."""

    result = await service.search_library("  radiohead  ")

    assert fake_client.calls == [("search3", ("radiohead",))]
    assert result["artists"][0]["id"] == "54"


@pytest.mark.asyncio
async def test_get_cover_art_passes_id_and_size(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    """``get_cover_art`` forwards the id and optional size."""

    data = await service.get_cover_art("al-12", 300)

    assert data == b"\x89PNG-fake"
    assert fake_client.calls == [("get_cover_art", ("al-12", 300))]


@pytest.mark.asyncio
async def test_get_stats_sums_from_index_and_scan_status(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    """Artists counted, albums summed, tracks from the scan status."""

    stats = await service.get_stats()

    assert stats == {"artists": 2, "albums": 29, "tracks": 1847}
    assert ("get_artists", ()) in fake_client.calls
    assert ("get_scan_status", ()) in fake_client.calls


@pytest.mark.asyncio
async def test_get_stats_handles_null_album_counts(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    """A missing ``albumCount`` contributes zero, not a crash."""

    fake_client.artists_index = {
        "index": [{"name": "R", "artist": [{"id": "1", "name": "X"}]}]
    }

    stats = await service.get_stats()

    assert stats == {"artists": 1, "albums": 0, "tracks": 1847}


@pytest.mark.asyncio
@pytest.mark.parametrize("list_type", ["bogus", "", "NEWEST"])
async def test_list_albums_unknown_type_raises(
    service: LibraryService, list_type: str
) -> None:
    """Unknown list types raise a 422-mapped ``OwnifyError``."""

    with pytest.raises(OwnifyError):
        await service.list_albums(list_type, 30, 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("size", [0, -1, 101])
async def test_list_albums_bad_size_raises(service: LibraryService, size: int) -> None:
    """Sizes outside 1..100 raise a 422-mapped ``OwnifyError``."""

    with pytest.raises(OwnifyError):
        await service.list_albums("newest", size, 0)


@pytest.mark.asyncio
async def test_list_albums_negative_offset_raises(
    service: LibraryService,
) -> None:
    """A negative offset raises a 422-mapped ``OwnifyError``."""

    with pytest.raises(OwnifyError):
        await service.list_albums("newest", 30, -1)


@pytest.mark.asyncio
async def test_empty_query_raises(service: LibraryService) -> None:
    """An empty search query raises a 422-mapped ``OwnifyError``."""

    with pytest.raises(OwnifyError):
        await service.search_library("   ")


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_id", ["", "   "])
async def test_empty_ids_raise(service: LibraryService, bad_id: str) -> None:
    """Empty artist/album/cover-art ids raise a 422-mapped ``OwnifyError``."""

    with pytest.raises(OwnifyError):
        await service.get_artist(bad_id)
    with pytest.raises(OwnifyError):
        await service.get_album(bad_id)
    with pytest.raises(OwnifyError):
        await service.get_cover_art(bad_id, None)


@pytest.mark.asyncio
async def test_navidrome_unreachable_propagates_external_service_error() -> None:
    """``ExternalServiceError`` from the client propagates unchanged."""

    class BrokenClient(FakeNavidromeClient):
        async def get_artists(self) -> dict[str, Any]:
            raise ExternalServiceError("navidrome getArtists request failed")

    service = LibraryService(BrokenClient())

    with pytest.raises(ExternalServiceError):
        await service.list_artists()


def test_service_uses_only_pure_reshapers() -> None:
    """The reshaper import surface stays pure (no client coupling)."""

    assert reshape_artists_index({}) == []


@pytest.mark.parametrize(
    ("requested", "sent"),
    [
        (None, None),
        (1, 150),
        (150, 150),
        (151, 300),
        (300, 300),
        (600, 600),
        (601, 1200),
        (1200, 1200),
        (99999, 1200),
    ],
)
@pytest.mark.asyncio
async def test_cover_art_size_is_snapped_to_a_canonical_size(
    service: LibraryService,
    fake_client: FakeNavidromeClient,
    requested: int | None,
    sent: int | None,
) -> None:
    await service.get_cover_art("al-1", requested)

    assert fake_client.calls[-1] == ("get_cover_art", ("al-1", sent))


@pytest.mark.asyncio
async def test_albums_of_a_genre_come_whatever_the_type() -> None:
    client = FakeNavidromeClient()
    service = LibraryService(client)  # type: ignore[arg-type]

    albums = await service.list_albums("newest", 30, 60, genre="R&B")
    await service.list_albums("newest", 30, 0, "lossless", "R&B")

    assert [album["name"] for album in albums] == ["OK Computer"]
    assert client.calls == [
        ("get_album_list", ("byGenre", 30, 60, "R&B")),
        ("get_album_list", ("byGenre", 500, 0, "R&B")),
    ]


@pytest.mark.asyncio
async def test_genres_are_listed_by_name() -> None:
    genres = await LibraryService(FakeNavidromeClient()).list_genres()  # type: ignore[arg-type]

    assert genres == [
        {"name": "Post-Punk", "albums": 2, "tracks": 5},
        {"name": "rock", "albums": 1, "tracks": 12},
        {"name": "Электроника", "albums": 1, "tracks": 3},
    ]


@pytest.mark.asyncio
async def test_instrumentals_are_no_tracks_of_the_album(
    service: LibraryService, fake_client: FakeNavidromeClient
) -> None:
    fake_client.album_block = {
        **_ALBUM_BLOCK,
        "songCount": 2,
        "duration": 568,
        "song": [
            *_ALBUM_BLOCK["song"],
            {"id": "102", "title": "Airbag (Instrumental)", "duration": 284,
             "discNumber": 99},
        ],
    }  # fmt: skip
    detail = await service.get_album("12")
    assert [song["id"] for song in detail["songs"]] == ["101"]
    assert (detail["track_count"], detail["duration_ms"]) == (1, 284_000)
