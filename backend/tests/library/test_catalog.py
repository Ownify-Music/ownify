"""Unit tests for the pure Subsonic-to-TMA catalog reshapers."""

from __future__ import annotations

import pytest

from app.library.catalog import (
    reshape_album,
    reshape_album_list,
    reshape_artist,
    reshape_artists_index,
    reshape_search,
)

_ARTISTS_INDEX = {
    "ignoredArticles": "The ",
    "index": [
        {
            "name": "R",
            "artist": [
                {"id": "54", "name": "Radiohead", "albumCount": 8, "coverArt": "ar-54"},
                {"id": "55", "name": "Rush", "albumCount": 21},
            ],
        },
        {
            "name": "N",
            "artist": [{"id": "7", "name": "Nick Drake", "albumCount": 3}],
        },
    ],
}

_FULL_ALBUM = {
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

_FULL_SONG = {
    "id": "101",
    "title": "Airbag",
    "track": 1,
    "duration": 284,
    "suffix": "flac",
    "bitRate": 983,
    "size": 35000000,
}


def test_reshape_artists_index_flattens_two_letter_groups() -> None:
    """The letter-grouped index flattens into one list in index order."""

    artists = reshape_artists_index(_ARTISTS_INDEX)

    assert [a["id"] for a in artists] == ["54", "55", "7"]
    assert artists[0] == {
        "id": "54",
        "name": "Radiohead",
        "album_count": 8,
        "cover_art_id": "ar-54",
    }
    assert artists[1]["cover_art_id"] is None
    assert artists[2]["name"] == "Nick Drake"


def test_reshape_artists_index_empty_index_returns_empty_list() -> None:
    """An empty Subsonic index yields an empty list, not an error."""

    assert reshape_artists_index({"index": []}) == []
    assert reshape_artists_index({}) == []


def test_reshape_artist_detail_with_albums() -> None:
    """The artist detail carries the summary fields plus reshaped albums."""

    artist_block = {
        "id": "54",
        "name": "Radiohead",
        "albumCount": 1,
        "coverArt": "ar-54",
        "album": [_FULL_ALBUM],
    }

    detail = reshape_artist(artist_block)

    assert detail["id"] == "54"
    assert detail["name"] == "Radiohead"
    assert detail["album_count"] == 1
    assert detail["cover_art_id"] == "ar-54"
    assert detail["albums"] == [
        {
            "id": "12",
            "name": "OK Computer",
            "artist": "Radiohead",
            "artist_id": "54",
            "year": 1997,
            "track_count": 12,
            "duration_ms": 2_580_000,
            "cover_art_id": "al-12",
            "genre": "Alternative Rock",
        }
    ]


def test_reshape_album_list_full_fields_duration_converted() -> None:
    """Durations convert seconds → milliseconds; all fields map exactly."""

    albums = reshape_album_list({"album": [_FULL_ALBUM]})

    assert albums == [
        {
            "id": "12",
            "name": "OK Computer",
            "artist": "Radiohead",
            "artist_id": "54",
            "year": 1997,
            "track_count": 12,
            "duration_ms": 2_580_000,
            "cover_art_id": "al-12",
            "genre": "Alternative Rock",
        }
    ]


def test_reshape_album_list_missing_optional_fields_become_none() -> None:
    """Missing year/genre/coverArt/duration map to None — never exceptions."""

    albums = reshape_album_list(
        {"album": [{"id": "13", "name": "Kid A", "artistId": "54"}]}
    )

    assert albums == [
        {
            "id": "13",
            "name": "Kid A",
            "artist": None,
            "artist_id": "54",
            "year": None,
            "track_count": None,
            "duration_ms": None,
            "cover_art_id": None,
            "genre": None,
        }
    ]


def test_reshape_album_list_zero_year_treated_as_absent() -> None:
    """A zero year (Subsonic's 'unknown') maps to None."""

    albums = reshape_album_list({"album": [{"id": "1", "name": "X", "year": 0}]})

    assert albums[0]["year"] is None


def test_reshape_album_detail_with_songs() -> None:
    """The album detail carries the album fields plus reshaped songs."""

    album_block = dict(_FULL_ALBUM, song=[_FULL_SONG])

    detail = reshape_album(album_block)

    assert detail["id"] == "12"
    assert detail["duration_ms"] == 2_580_000
    assert detail["songs"] == [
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
        }
    ]


def test_reshape_album_detail_song_missing_optional_fields() -> None:
    """A song without suffix/bitRate/size maps them to None."""

    detail = reshape_album({"id": "1", "name": "X", "song": [{"id": "9"}]})

    assert detail["songs"] == [
        {
            "id": "9",
            "title": None,
            "track_number": None,
            "duration_ms": None,
            "suffix": None,
            "bit_rate": None,
            "size_bytes": None,
            "disc_number": None,
            "format": None,
        }
    ]


def test_reshape_search_three_groups_populated_independently() -> None:
    """Artists, albums, and songs reshape into their three groups."""

    result = reshape_search(
        {
            "artist": [{"id": "54", "name": "Radiohead", "albumCount": 8}],
            "album": [_FULL_ALBUM],
            "song": [
                dict(
                    _FULL_SONG,
                    artist="Radiohead",
                    artistId="54",
                    album="OK Computer",
                    albumId="12",
                )
            ],
        }
    )

    assert result["artists"] == [
        {"id": "54", "name": "Radiohead", "album_count": 8, "cover_art_id": None}
    ]
    assert result["albums"][0]["id"] == "12"
    assert result["songs"] == [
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
            "artist": "Radiohead",
            "artist_id": "54",
            "album": "OK Computer",
            "album_id": "12",
        }
    ]


def test_reshape_search_empty_results() -> None:
    """An empty search result yields three empty lists, not errors."""

    assert reshape_search({}) == {"artists": [], "albums": [], "songs": []}


def test_reshapers_are_pure_no_mutation() -> None:
    """Reshapers never mutate their input structures."""

    index = {"index": [{"name": "R", "artist": [{"id": "54", "name": "X"}]}]}
    snapshot = repr(index)

    reshape_artists_index(index)

    assert repr(index) == snapshot


@pytest.mark.parametrize("malformed", [None, "string", 42, [1, 2]])
def test_reshape_functions_tolerate_malformed_input(malformed: object) -> None:
    """Non-mapping inputs degrade to empty DTOs instead of raising."""

    assert reshape_artists_index(malformed) == []  # type: ignore[arg-type]
    assert reshape_album_list(malformed) == []  # type: ignore[arg-type]
    assert reshape_search(malformed) == {  # type: ignore[arg-type]
        "artists": [],
        "albums": [],
        "songs": [],
    }
