"""The public catalogs that confirm a track: Deezer, then the iTunes Store.

Both are asked without an account. Only names, a cover and the address of a
short preview are read; the address is asked for when somebody wants to listen,
because Deezer's expire within minutes.
"""

from __future__ import annotations

import asyncio
import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from typing import Any, Protocol

import httpx

from app.names import fold, same_artist, same_title

DEEZER = "deezer"
ITUNES = "itunes"
_TIMEOUT = 8.0
_DEEZER_AT_ONCE = 4
_NO_DATA = 800
# the store allows about twenty requests a minute
_ITUNES_PAUSE = 3.0
_ID = re.compile(r"\d{1,20}")


class CatalogError(Exception):
    """A catalog does not answer."""


@dataclass(frozen=True)
class CatalogTrack:
    """A track as a catalog has it."""

    artist: str
    title: str
    album: str | None
    year: int | None
    cover: str | None
    link: str | None
    source: str
    source_id: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Preview:
    """The address of a track's preview, and its names to look elsewhere."""

    url: str | None
    artist: str
    title: str


class Catalog(Protocol):
    """One public catalog."""

    name: str

    async def find(self, artist: str, title: str) -> CatalogTrack | None: ...

    async def complete(self, track: CatalogTrack) -> CatalogTrack: ...

    async def preview(self, track_id: str) -> Preview | None: ...


def _year(date: object) -> int | None:
    found = re.match(r"(\d{4})-", str(date or ""))
    return int(found[1]) if found and found[1] != "0000" else None


def _best_match(
    tracks: list[CatalogTrack], artist: str, title: str
) -> CatalogTrack | None:
    """The first match whose title is written the same way, or the first one."""
    matches = [
        track
        for track in tracks
        if same_artist(track.artist, artist) and same_title(track.title, title)
    ]
    exact = [track for track in matches if fold(track.title) == fold(title)]
    return next(iter(exact or matches), None)


async def _get_json(
    http: httpx.AsyncClient, url: str, params: dict[str, str] | None = None
) -> dict[str, Any]:
    try:
        response = await http.get(url, params=params, timeout=_TIMEOUT)
        response.raise_for_status()
        body = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise CatalogError(f"{url}: {error or type(error).__name__}") from None
    if not isinstance(body, dict):
        raise CatalogError(f"{url}: not an object")
    return body


class DeezerCatalog:
    """The public API of Deezer."""

    name = DEEZER

    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http
        self._limiter = asyncio.Semaphore(_DEEZER_AT_ONCE)

    async def find(self, artist: str, title: str) -> CatalogTrack | None:
        body = await self._get(
            "/search/track", {"q": f"{artist} {title}", "limit": "10"}
        )
        tracks = [_deezer_track(item) for item in body.get("data") or []]
        return _best_match(tracks, artist, title)

    async def complete(self, track: CatalogTrack) -> CatalogTrack:
        """The track with its year, which a search does not tell."""
        body = await self._get(f"/track/{track.source_id}")
        album = body.get("album") or {}
        year = _year(album.get("release_date")) or _year(body.get("release_date"))
        return CatalogTrack(**{**track.as_dict(), "year": year})

    async def preview(self, track_id: str) -> Preview | None:
        if not _ID.fullmatch(track_id):
            return None
        body = await self._get(f"/track/{track_id}")
        if "id" not in body:
            return None
        track = _deezer_track(body)
        return Preview(body.get("preview") or None, track.artist, track.title)

    async def _get(
        self, path: str, params: dict[str, str] | None = None
    ) -> dict[str, Any]:
        async with self._limiter:
            body = await _get_json(self._http, f"https://api.deezer.com{path}", params)
        error = body.get("error")
        if error and error.get("code") != _NO_DATA:
            # over the quota it answers 200 as well
            raise CatalogError(f"{path}: {error.get('message')}")
        return {} if error else body


def _deezer_track(item: dict[str, Any]) -> CatalogTrack:
    album = item.get("album") or {}
    return CatalogTrack(
        artist=str((item.get("artist") or {}).get("name") or ""),
        title=str(item.get("title") or ""),
        album=album.get("title"),
        year=None,
        cover=album.get("cover_medium"),
        link=item.get("link"),
        source=DEEZER,
        source_id=str(item.get("id") or ""),
    )


class ItunesCatalog:
    """The search API of the iTunes Store, asked slowly."""

    name = ITUNES

    def __init__(
        self,
        http: httpx.AsyncClient,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._http = http
        self._clock = clock
        self._sleep = sleep
        self._turn = asyncio.Lock()
        self._next = 0.0

    async def find(self, artist: str, title: str) -> CatalogTrack | None:
        items = await self._get(
            "/search", {"term": f"{artist} {title}", "entity": "song", "limit": "10"}
        )
        return _best_match([_itunes_track(item) for item in items], artist, title)

    async def complete(self, track: CatalogTrack) -> CatalogTrack:
        return track

    async def preview(self, track_id: str) -> Preview | None:
        if not _ID.fullmatch(track_id):
            return None
        for item in await self._get("/lookup", {"id": track_id}):
            track = _itunes_track(item)
            return Preview(item.get("previewUrl") or None, track.artist, track.title)
        return None

    async def _get(self, path: str, params: dict[str, str]) -> list[dict[str, Any]]:
        async with self._turn:
            wait = self._next - self._clock()
            if wait > 0:
                await self._sleep(wait)
            self._next = self._clock() + _ITUNES_PAUSE
        body = await _get_json(self._http, f"https://itunes.apple.com{path}", params)
        return [i for i in body.get("results") or [] if i.get("kind") == "song"]


def _itunes_track(item: dict[str, Any]) -> CatalogTrack:
    cover = item.get("artworkUrl100")
    return CatalogTrack(
        artist=str(item.get("artistName") or ""),
        title=str(item.get("trackName") or ""),
        album=item.get("collectionName"),
        year=_year(item.get("releaseDate")),
        cover=cover.replace("100x100", "300x300") if cover else None,
        link=item.get("trackViewUrl"),
        source=ITUNES,
        source_id=str(item.get("trackId") or ""),
    )


async def preview_address(
    catalogs: list[Catalog], source: str, track_id: str
) -> str | None:
    """A fresh address of the track's preview, from another catalog if need be."""
    known = next((c for c in catalogs if c.name == source), None)
    if known is None:
        return None
    found = await known.preview(track_id)
    if found is None or found.url:
        return found.url if found else None
    for catalog in catalogs:
        if catalog is known:
            continue
        other = await catalog.find(found.artist, found.title)
        if other:
            again = await catalog.preview(other.source_id)
            return again.url if again else None
    return None
