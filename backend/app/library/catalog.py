"""Pure Subsonic-to-TMA catalog reshapers.

Every function here is pure: Subsonic JSON in, DTO dict out. No I/O, no
client imports, no settings access — the whole catalog surface is
unit-testable with canned JSON fixtures. Missing optional Subsonic fields
become ``None`` — never exceptions (the Subsonic ecosystem is inconsistent
about optional fields). Durations convert seconds → milliseconds HERE: the
TMA contract speaks milliseconds.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypedDict

from app.library.album_details import song_format

TmaArtist = dict[str, Any]
TmaAlbum = dict[str, Any]
TmaSong = dict[str, Any]
TmaArtistDetail = dict[str, Any]
TmaAlbumDetail = dict[str, Any]
TmaSearchResults = dict[str, Any]


def _as_dict(value: Any) -> Mapping[str, Any]:
    """Return ``value`` when it is a mapping, else an empty mapping."""
    return value if isinstance(value, Mapping) else {}


def _as_list(value: Any) -> list[Any]:
    """Return ``value`` when it is a list, else an empty list."""
    return value if isinstance(value, list) else []


def _opt_str(source: Mapping[str, Any], key: str) -> str | None:
    """Extract an optional string field (``None`` when absent or empty)."""
    value = _as_dict(source).get(key)
    if value is None or value == "":
        return None
    return str(value)


def _opt_int(source: Mapping[str, Any], key: str) -> int | None:
    """Extract an optional int field (``None`` when absent or empty)."""
    value = _as_dict(source).get(key)
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _duration_ms(source: Mapping[str, Any]) -> int | None:
    """Convert a Subsonic ``duration`` (seconds) to milliseconds."""
    seconds = _opt_int(source, "duration")
    return None if seconds is None else seconds * 1000


def reshape_artist_summary(source: Mapping[str, Any]) -> TmaArtist:
    """Reshape one Subsonic artist entry into the TMA artist DTO."""
    source_dict = _as_dict(source)
    return {
        "id": _opt_str(source_dict, "id"),
        "name": _opt_str(source_dict, "name"),
        "album_count": _opt_int(source_dict, "albumCount"),
        "cover_art_id": _opt_str(source_dict, "coverArt"),
    }


def reshape_album_summary(source: Mapping[str, Any]) -> TmaAlbum:
    """Reshape one Subsonic album entry into the TMA album DTO."""
    source_dict = _as_dict(source)
    year = _opt_int(source_dict, "year")
    return {
        "id": _opt_str(source_dict, "id"),
        "name": _opt_str(source_dict, "name"),
        "artist": _opt_str(source_dict, "artist"),
        "artist_id": _opt_str(source_dict, "artistId"),
        "year": None if year == 0 else year,
        "track_count": _opt_int(source_dict, "songCount"),
        "duration_ms": _duration_ms(source_dict),
        "cover_art_id": _opt_str(source_dict, "coverArt"),
        "genre": _opt_str(source_dict, "genre"),
    }


def reshape_song(source: Mapping[str, Any]) -> TmaSong:
    """Reshape one Subsonic song entry into the TMA song DTO."""
    source_dict = _as_dict(source)
    audio_format = song_format(source_dict)
    return {
        "id": _opt_str(source_dict, "id"),
        "title": _opt_str(source_dict, "title"),
        "track_number": _opt_int(source_dict, "track"),
        "disc_number": _opt_int(source_dict, "discNumber"),
        "duration_ms": _duration_ms(source_dict),
        "suffix": _opt_str(source_dict, "suffix"),
        "bit_rate": _opt_int(source_dict, "bitRate"),
        "size_bytes": _opt_int(source_dict, "size"),
        "format": audio_format.label() if audio_format else None,
    }


def reshape_search_song(source: Mapping[str, Any]) -> TmaSong:
    """Reshape one ``search3`` song entry (adds album context fields)."""
    source_dict = _as_dict(source)
    song = reshape_song(source_dict)
    song["artist"] = _opt_str(source_dict, "artist")
    song["artist_id"] = _opt_str(source_dict, "artistId")
    song["album"] = _opt_str(source_dict, "album")
    song["album_id"] = _opt_str(source_dict, "albumId")
    return song


def reshape_artists_index(subsonic: Mapping[str, Any]) -> list[TmaArtist]:
    """Flatten the Subsonic ``artists`` index into a flat TMA artist list.

    The Subsonic index groups artists by first letter
    (``index: [{name: "A", artist: [...]}, ...]``) — the TMA wants one flat
    list in index order.
    """
    subsonic_dict = _as_dict(subsonic)
    artists: list[TmaArtist] = []
    for letter_group in _as_list(subsonic_dict.get("index")):
        for artist in _as_list(_as_dict(letter_group).get("artist")):
            artists.append(reshape_artist_summary(_as_dict(artist)))
    return artists


def reshape_artist(subsonic: Mapping[str, Any]) -> TmaArtistDetail:
    """Reshape the Subsonic ``artist`` block into the TMA artist detail."""
    subsonic_dict = _as_dict(subsonic)
    detail = reshape_artist_summary(subsonic_dict)
    detail["albums"] = [
        reshape_album_summary(_as_dict(album))
        for album in _as_list(subsonic_dict.get("album"))
    ]
    return detail


class TmaGenre(TypedDict):
    """A genre of the files with what carries it."""

    name: str
    albums: int
    tracks: int


def reshape_genres(genres: list[dict[str, Any]]) -> list[TmaGenre]:
    """The genres by name; one without a name or without albums is left out."""
    found = [
        TmaGenre(
            name=str(item.get("value") or "").strip(),
            albums=int(item.get("albumCount") or 0),
            tracks=int(item.get("songCount") or 0),
        )
        for item in genres
    ]
    return sorted(
        (genre for genre in found if genre["name"] and genre["albums"]),
        key=lambda genre: genre["name"].casefold(),
    )


def reshape_album_list(subsonic: Mapping[str, Any]) -> list[TmaAlbum]:
    """Reshape the Subsonic ``albumList2`` block into TMA album DTOs."""
    subsonic_dict = _as_dict(subsonic)
    return [
        reshape_album_summary(_as_dict(album))
        for album in _as_list(subsonic_dict.get("album"))
    ]


def reshape_album(subsonic: Mapping[str, Any]) -> TmaAlbumDetail:
    """Reshape the Subsonic ``album`` block into the TMA album detail."""
    subsonic_dict = _as_dict(subsonic)
    detail = reshape_album_summary(subsonic_dict)
    detail["songs"] = [
        reshape_song(_as_dict(song)) for song in _as_list(subsonic_dict.get("song"))
    ]
    return detail


def reshape_search(subsonic: Mapping[str, Any]) -> TmaSearchResults:
    """Reshape the Subsonic ``searchResult3`` block into the TMA search DTO."""
    subsonic_dict = _as_dict(subsonic)
    return {
        "artists": [
            reshape_artist_summary(_as_dict(artist))
            for artist in _as_list(subsonic_dict.get("artist"))
        ],
        "albums": [
            reshape_album_summary(_as_dict(album))
            for album in _as_list(subsonic_dict.get("album"))
        ],
        "songs": [
            reshape_search_song(_as_dict(song))
            for song in _as_list(subsonic_dict.get("song"))
        ],
    }
