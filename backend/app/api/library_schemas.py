"""Request/response models: the catalog, scans, storage and deletion."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class DeletionTargets(BaseModel):
    """Albums and songs of the library by their Navidrome ids."""

    albums: list[str] = Field(default_factory=list, max_length=100)
    songs: list[str] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def _something(self) -> DeletionTargets:
        if not 1 <= len(self.albums) + len(self.songs) <= 100:
            raise ValueError("name 1 to 100 albums and songs")
        return self


class DeletionItem(BaseModel):
    """An album or a track that goes."""

    kind: Literal["album", "track"]
    id: str
    title: str
    artist: str | None = None
    # files Ownify knows
    tracks: int


class DeletionPreview(BaseModel):
    """What a deletion would do."""

    items: list[DeletionItem]
    tracks: int
    free_bytes: int
    # held by another copy of the same file, so it does not become free
    shared_bytes: int = 0
    # songs whose file Ownify does not know: they stay
    unknown_tracks: int = 0
    requested_by_others: bool = False


class DeletionResult(DeletionPreview):
    """What a deletion did."""

    # titles of the files that could not be removed: they stay in the library
    failed: list[str] = Field(default_factory=list)


class StorageAreaView(BaseModel):
    """What one part of Ownify takes on the disk."""

    name: str
    bytes: int
    # what a clean-up would free of it
    cleanable_bytes: int


class StorageResponse(BaseModel):
    """The disk of the library; ``None``: it could not be read."""

    total_bytes: int | None
    free_bytes: int | None
    low: bool
    # 0: nobody is warned
    warn_below_bytes: int
    # 0: only on start and on demand
    scan_interval_hours: float
    areas: list[StorageAreaView]
    can_clean_up: bool


class CleanUpResponse(BaseModel):
    """What a clean-up freed."""

    freed_bytes: int


class LyricsCounts(BaseModel):
    """How the lyrics of the library's files came out."""

    translated: int
    synced: int
    plain: int
    instrumental: int


class GenreResponse(BaseModel):
    """A genre of the files."""

    name: str
    albums: int
    tracks: int


class LibraryStatsResponse(BaseModel):
    """The library in numbers; ``null`` for what could not be read."""

    artists: int | None = None
    albums: int | None = None
    tracks: int | None = None
    # the audio files, without covers and lyrics
    size_bytes: int | None = None
    lyrics: LyricsCounts | None = None
    # the largest ones by tracks
    genres: list[GenreResponse] | None = None


class TmaGenresResponse(BaseModel):
    """Response of ``GET /api/v1/tma/genres``: every genre, by name."""

    items: list[GenreResponse]


class TmaArtistResponse(BaseModel):
    """One artist entry of the TMA catalog (nullable Subsonic fields)."""

    id: str | None = None
    name: str | None = None
    album_count: int | None = None
    cover_art_id: str | None = None


class ArtistBiographyResponse(BaseModel):
    """The introduction of a Wikipedia article."""

    text: str
    # ISO 639-1: the reader's language, or ``en`` when it has no article
    language: str
    url: str
    license: str


class SimilarArtistResponse(BaseModel):
    """An artist the same people listen to; ``library_id`` when it is there."""

    name: str
    mbid: str
    library_id: str | None = None


class ArtistProfileResponse(BaseModel):
    """What is known about an artist.

    ``pending``: parts are still being read, ask again in two seconds.
    ``unknown``: nobody certain, only the library fields are filled.
    ``disabled``: ``ARTIST_INFO_ENABLED=false``.
    """

    state: Literal["ready", "pending", "unknown", "disabled"]
    name: str
    mbid: str | None = None
    library_id: str | None = None
    albums_in_library: int = 0
    genres: list[str] = []
    biography: ArtistBiographyResponse | None = None
    similar: list[SimilarArtistResponse] = []


class TmaSongResponse(BaseModel):
    """One song entry of an album detail (nullable Subsonic fields)."""

    id: str | None = None
    title: str | None = None
    track_number: int | None = None
    duration_ms: int | None = None
    suffix: str | None = None
    bit_rate: int | None = None
    size_bytes: int | None = None
    disc_number: int | None = None
    # e.g. "FLAC 24/96", "MP3 320"
    format: str | None = None


class TmaAlbumSongResponse(TmaSongResponse):
    """A song of the album page with the state of its lyrics.

    The lyrics fields are null when no request knows the song.
    """

    lyrics_status: str | None = None
    source_language: str | None = None
    synced: bool | None = None
    # the row in the album's `request_id`; null for a track of another request
    track_id: int | None = None


class TmaAlbumResponse(BaseModel):
    """One album entry of the TMA catalog (nullable Subsonic fields)."""

    id: str | None = None
    name: str | None = None
    artist: str | None = None
    artist_id: str | None = None
    year: int | None = None
    track_count: int | None = None
    duration_ms: int | None = None
    cover_art_id: str | None = None
    genre: str | None = None
    # hires | lossless | lossy, and the label of the lowest format ("FLAC 24/96");
    # null when no request brought the album
    quality: Literal["hires", "lossless", "lossy"] | None = None
    format: str | None = None


class TmaArtistDetailResponse(TmaArtistResponse):
    """One artist plus their albums (``GET /tma/artists/{id}``)."""

    albums: list[TmaAlbumResponse] = Field(default_factory=list)


class TmaAlbumDetailResponse(TmaAlbumResponse):
    """One album plus its songs (``GET /tma/albums/{id}``)."""

    # the user's own request that brought the album
    request_id: str | None = None
    # the library scan found the files, nothing was requested
    registered_by_scan: bool = False
    # null = not checked
    gapless: bool | None = None
    size_bytes: int | None = None
    songs: list[TmaAlbumSongResponse] = Field(default_factory=list)


class TmaArtistsResponse(BaseModel):
    """Response of ``GET /api/v1/tma/artists`` — the flattened index."""

    items: list[TmaArtistResponse] = Field(default_factory=list)
    total: int = 0


class TmaAlbumsResponse(BaseModel):
    """Response of ``GET /api/v1/tma/albums`` — one page of the list."""

    items: list[TmaAlbumResponse] = Field(default_factory=list)
    offset: int = 0
    size: int = 30


class TmaWeeklyAlbumResponse(BaseModel):
    """Response of ``GET /api/v1/tma/weekly-album``; ``null`` = none this week."""

    album: TmaAlbumResponse | None = None


class TmaSearchSongResponse(TmaSongResponse):
    """One ``search3`` song entry with its album/artist context."""

    artist: str | None = None
    artist_id: str | None = None
    album: str | None = None
    album_id: str | None = None


class TmaSearchLibraryResponse(BaseModel):
    """Response of ``GET /api/v1/tma/search-library`` — three result groups."""

    artists: list[TmaArtistResponse] = Field(default_factory=list)
    albums: list[TmaAlbumResponse] = Field(default_factory=list)
    songs: list[TmaSearchSongResponse] = Field(default_factory=list)


class LibraryScanRequest(BaseModel):
    """Body of ``POST /api/v1/library/scan``: who asked (owns the new requests)."""

    telegram_user_id: int


class LibraryScanResponse(BaseModel):
    """A library scan started; its summary arrives as a notification."""

    started: bool = True


class LibraryScanFolder(BaseModel):
    """A folder a scan registered."""

    artist_name: str | None = None
    album_name: str | None = None


class LibraryScanResult(BaseModel):
    """What the latest finished scan did."""

    registered: int
    settling: int
    albums: list[LibraryScanFolder] = Field(default_factory=list)
    finished_at: float | None = None


class LibraryScanStatus(BaseModel):
    """Response of ``GET /api/v1/tma/library/scan``."""

    running: bool
    last: LibraryScanResult | None = None
