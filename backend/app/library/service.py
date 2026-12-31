"""LibraryService — catalog operations over the injected NavidromeClient.

Each read is a client call and a pure reshape from
:mod:`app.library.catalog`; albums are joined with what their requests know
(:mod:`app.library.album_quality`). Input
validation raises :class:`OwnifyError` subclasses mapped to HTTP 422 by the
API layer; Navidrome unavailability propagates as ``ExternalServiceError``
(mapped to 502).
"""

from __future__ import annotations

from typing import Any, NamedTuple

from app.core.errors import OwnifyError
from app.core.navidrome_client import NavidromeClient
from app.db.models import Track
from app.library.album_details import TrackLookup, describe_songs, song_format
from app.library.album_quality import (
    AlbumKey,
    AlbumQualityIndex,
    AlbumRecord,
    LibraryEntry,
    QualityClass,
    album_key,
)
from app.library.audio_files import INSTRUMENTAL_DISC
from app.library.catalog import (
    TmaAlbum,
    TmaAlbumDetail,
    TmaArtist,
    TmaArtistDetail,
    TmaGenre,
    TmaSearchResults,
    TmaSong,
    reshape_album,
    reshape_album_list,
    reshape_artist,
    reshape_artists_index,
    reshape_genres,
    reshape_search,
    reshape_search_song,
)
from app.pipeline.audio_format import AudioFormat

ALBUM_LIST_TYPES: frozenset[str] = frozenset(
    {"newest", "recent", "frequent", "random", "alphabeticalByName"}
)

# the list of one genre, which Navidrome sorts by the name of the album
_BY_GENRE = "byGenre"

_MAX_PAGE_SIZE = 100
# the largest page Subsonic allows, for reading through the whole list
_SCAN_PAGE_SIZE = 500


class SongFacts(NamedTuple):
    """A song of the catalog, its cover, MusicBrainz id and format."""

    song: TmaSong
    cover_art_id: str | None
    recording_id: str | None
    audio: AudioFormat | None


class LibraryService:
    """The TMA-facing catalog facade over the Subsonic read methods."""

    def __init__(
        self,
        navidrome_client: NavidromeClient,
        album_index: AlbumQualityIndex | None = None,
    ) -> None:
        """Store the transport client and the index of the requests' albums.

        Without the index every album comes without its quality.
        """
        self._navidrome = navidrome_client
        self._index = album_index

    async def list_artists(self) -> list[TmaArtist]:
        """Return the flattened artists index."""
        return reshape_artists_index(await self._navidrome.get_artists())

    async def get_artist(self, artist_id: str) -> TmaArtistDetail:
        """Return one artist with their albums."""
        self._validate_id(artist_id, "artist_id")
        artist = reshape_artist(await self._navidrome.get_artist(artist_id))
        artist["albums"] = await self._with_quality(artist["albums"])
        return artist

    async def list_albums(
        self,
        list_type: str,
        size: int,
        offset: int,
        quality: QualityClass | None = None,
        genre: str | None = None,
    ) -> list[TmaAlbum]:
        """Return a page of albums for the given list type.

        With ``genre`` the albums of that genre by name, whatever the type.

        With ``quality`` only the albums of that class, in the same order;
        ``offset`` counts those albums.
        """
        self._validate_album_list_params(list_type, size, offset)
        if quality is None:
            return await self._album_page(list_type, size, offset, genre)
        found: list[TmaAlbum] = []
        start = 0
        while len(found) < offset + size:
            page = await self._album_page(list_type, _SCAN_PAGE_SIZE, start, genre)
            found.extend(album for album in page if album["quality"] == quality)
            start += _SCAN_PAGE_SIZE
            if len(page) < _SCAN_PAGE_SIZE:
                break
        return found[offset : offset + size]

    async def _album_page(
        self, list_type: str, size: int, offset: int, genre: str | None
    ) -> list[TmaAlbum]:
        if genre:
            page = await self._navidrome.get_album_list(_BY_GENRE, size, offset, genre)
        else:
            page = await self._navidrome.get_album_list(list_type, size, offset)
        return await self._with_quality(reshape_album_list(page))

    async def list_genres(self) -> list[TmaGenre]:
        """The genres of the files, by name."""
        return reshape_genres(await self._navidrome.get_genres())

    async def _with_quality(self, albums: list[TmaAlbum]) -> list[TmaAlbum]:
        """The albums with ``quality`` and ``format`` from their requests."""
        known = await self._index.albums() if self._index is not None else {}
        for album in albums:
            key = album_key(album["artist"], album["name"])
            record = known.get(key) if key else None
            album["quality"] = record.quality if record else None
            album["format"] = record.format if record else None
        return albums

    async def get_album(
        self, album_id: str, telegram_user_id: int | None = None
    ) -> TmaAlbumDetail:
        """Return one album with its songs and what its requests know.

        ``request_id`` is given only when the request belongs to
        ``telegram_user_id``: nobody else may open or repeat it.
        """
        self._validate_id(album_id, "album_id")
        album = reshape_album(await self._navidrome.get_album(album_id))
        _leave_out_instrumentals(album)
        await self._with_quality([album])
        sizes = [song["size_bytes"] for song in album["songs"]]
        album["size_bytes"] = sum(size or 0 for size in sizes) or None
        album.update(request_id=None, registered_by_scan=False, gapless=None)
        record = await self._record_of(album)
        if self._index is None or record is None:
            album["songs"] = describe_songs(album["songs"], [])
            return album
        album["gapless"] = record.gapless
        rows = await self._index.tracks(record)
        album["songs"] = describe_songs(album["songs"], rows)
        if telegram_user_id is not None:
            request = await self._index.owned_request(record, telegram_user_id)
            if request is not None:
                album["request_id"] = request.id
                album["registered_by_scan"] = request.source_type == "library"
                lookup = TrackLookup([t for t in rows if t.request_id == request.id])
                for song in album["songs"]:
                    track = lookup.find(song)
                    song["track_id"] = track.id if track else None
        return album

    async def get_song(self, song_id: str) -> TmaSong:
        """Return one song with the names of its album and artist."""
        self._validate_id(song_id, "song_id")
        return reshape_search_song(await self._navidrome.get_song(song_id))

    async def get_song_facts(self, song_id: str) -> SongFacts:
        """One song with what only its own page needs."""
        self._validate_id(song_id, "song_id")
        raw = await self._navidrome.get_song(song_id)
        return SongFacts(
            song=reshape_search_song(raw),
            cover_art_id=str(raw.get("coverArt") or "") or None,
            recording_id=str(raw.get("musicBrainzId") or "") or None,
            audio=song_format(raw),
        )

    async def album_track_rows(self, album: TmaAlbum) -> dict[str, Track]:
        """The track rows of an album's songs, by the id of the song."""
        record = await self._record_of(album)
        if self._index is None or record is None:
            return {}
        lookup = TrackLookup(await self._index.tracks(record))
        found = {song["id"]: lookup.find(song) for song in album["songs"]}
        return {song_id: row for song_id, row in found.items() if row is not None}

    async def _record_of(self, album: TmaAlbum) -> AlbumRecord | None:
        key = album_key(album["artist"], album["name"])
        if self._index is None or key is None:
            return None
        return (await self._index.albums()).get(key)

    async def find_album(
        self, artist: str | None, album: str | None
    ) -> LibraryEntry | None:
        """An album of the library by its names; ``None`` when it has none."""
        key = album_key(artist, album)
        if self._index is None or key is None:
            return None
        return (await self._index.entries(self._read_entries)).get(key)

    async def _read_entries(self) -> dict[AlbumKey, LibraryEntry]:
        entries: dict[AlbumKey, LibraryEntry] = {}
        start = 0
        while True:
            page = reshape_album_list(
                await self._navidrome.get_album_list(
                    "alphabeticalByName", _SCAN_PAGE_SIZE, start
                )
            )
            for album in page:
                key = album_key(album["artist"], album["name"])
                if key and album["id"]:
                    entries.setdefault(
                        key, LibraryEntry(album["id"], album["cover_art_id"])
                    )
            if len(page) < _SCAN_PAGE_SIZE:
                return entries
            start += _SCAN_PAGE_SIZE

    async def search_library(self, query: str) -> TmaSearchResults:
        """Search the owned library (artists + albums + songs)."""
        if not query or not query.strip():
            raise OwnifyError("search query must not be empty")
        results = reshape_search(await self._navidrome.search3(query.strip()))
        results["albums"] = await self._with_quality(results["albums"])
        return results

    async def get_cover_art(self, art_id: str, size: int | None) -> bytes:
        """Return raw cover-art image bytes, resized to a canonical size.

        The endpoint is public, so ``size`` is snapped to
        :data:`COVER_ART_SIZES` (:func:`canonical_cover_size`): Navidrome then
        resizes and caches at most a handful of variants per image instead of
        one per requested pixel value. ``None`` keeps the original image.
        """
        self._validate_id(art_id, "cover art id")
        if size is not None and size < 1:
            raise OwnifyError("cover art size must be a positive integer")
        return await self._navidrome.get_cover_art(art_id, canonical_cover_size(size))

    async def get_stats(self) -> dict[str, Any]:
        """Return library counts: artists, albums, and scanned tracks.

        Artists and albums are summed from the artists index; the track
        count comes from the Subsonic scan status.
        """
        artists_index = await self._navidrome.get_artists()
        scan_status = await self._navidrome.get_scan_status()
        artists = reshape_artists_index(artists_index)
        return {
            "artists": len(artists),
            "albums": sum(a["album_count"] or 0 for a in artists),
            "tracks": int(scan_status.get("count", 0)),
        }

    @staticmethod
    def _validate_id(value: str, name: str) -> None:
        """Reject empty entity ids with a 422-mapped error."""
        if not value or not value.strip():
            raise OwnifyError(f"{name} must not be empty")

    @staticmethod
    def _validate_album_list_params(list_type: str, size: int, offset: int) -> None:
        """Validate the album-list pagination parameters (422-mapped)."""
        if list_type not in ALBUM_LIST_TYPES:
            raise OwnifyError(
                f"unknown album list type: {list_type!r} "
                f"(expected one of {sorted(ALBUM_LIST_TYPES)})"
            )
        if not 1 <= size <= _MAX_PAGE_SIZE:
            raise OwnifyError(f"size must be between 1 and {_MAX_PAGE_SIZE}")
        if offset < 0:
            raise OwnifyError("offset must be >= 0")


def _leave_out_instrumentals(album: TmaAlbumDetail) -> None:
    """Instrumentals show on the pages of their tracks, not as tracks."""
    copies = [s for s in album["songs"] if s["disc_number"] == INSTRUMENTAL_DISC]
    if not copies:
        return
    album["songs"] = [song for song in album["songs"] if song not in copies]
    album["track_count"] = len(album["songs"])
    if album["duration_ms"]:
        album["duration_ms"] -= sum(song["duration_ms"] or 0 for song in copies)


# Sizes the public cover-art proxy asks Navidrome for (pixels, ascending).
COVER_ART_SIZES = (150, 300, 600, 1200)


def canonical_cover_size(size: int | None) -> int | None:
    """Snap a requested size to the smallest canonical size that covers it.

    Anything above the largest canonical size is capped to it; ``None``
    (original image) passes through unchanged.
    """
    if size is None:
        return None
    for canonical in COVER_ART_SIZES:
        if size <= canonical:
            return canonical
    return COVER_ART_SIZES[-1]
