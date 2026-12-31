"""ArtistService: what a client is shown about an artist.

A profile is put together from what is stored. Whatever is missing or old
is read by one task per artist: a caller waits for it a few seconds when
something is *missing* and then gets ``state: "pending"`` with the parts
there are; old parts are returned at once and replaced in the background. A
source that fails leaves its part empty and is not asked again for
:data:`RETRY_AFTER`.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.artists.biography import LICENSE, languages_for, read_biography
from app.artists.identity import ArtistIdentifier, is_real_artist
from app.artists.library_index import LibraryArtist, LibraryIndex
from app.artists.open_api import OpenApi
from app.artists.releases import ArtistReleases, stored_time
from app.artists.similar import read_similar
from app.config import Settings
from app.core.errors import ExternalServiceError
from app.core.musicbrainz_client import MusicBrainzClient
from app.db import repository
from app.db.models import Artist, ArtistBiography
from app.library.names import fold
from app.user_settings.locale import default_locale

logger = logging.getLogger(__name__)

TTL = timedelta(days=30)
RETRY_AFTER = timedelta(minutes=10)
WAIT_SECONDS = 4.0
MAX_GENRES = 6

READY = "ready"
PENDING = "pending"
UNKNOWN = "unknown"
DISABLED = "disabled"


@dataclass(frozen=True)
class ArtistQuery:
    """Whom a client asks about, and what helps to tell homonyms apart."""

    name: str
    albums: tuple[str, ...] = ()
    mbid: str | None = None
    library: LibraryArtist | None = None

    @property
    def key(self) -> str:
        return self.mbid or fold(self.name)


@dataclass
class _Stored:
    """The rows of one artist."""

    artist: Artist | None = None
    biographies: dict[str, ArtistBiography] = field(default_factory=dict)


class ArtistService:
    """Profiles, their cache, and the queue of newly imported artists."""

    def __init__(
        self,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        http_client: httpx.AsyncClient,
        musicbrainz: MusicBrainzClient,
        navidrome: Any,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        wait_seconds: float = WAIT_SECONDS,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._musicbrainz = musicbrainz
        self.api = OpenApi(http_client, settings.musicbrainz_contact)
        self._clock = clock
        self._wait = wait_seconds
        self.library = LibraryIndex(navidrome)
        self.releases = ArtistReleases(musicbrainz, session_factory, clock=clock)
        self.identifier = ArtistIdentifier(
            musicbrainz, self.releases, session_factory, clock=clock
        )
        self._running: dict[tuple[str, str], asyncio.Task[None]] = {}
        self._identifying: dict[str, asyncio.Task[str | None]] = {}
        self._failed: dict[tuple[str, str], datetime] = {}
        self._imported: asyncio.Queue[tuple[str, str | None]] = asyncio.Queue()

    @property
    def enabled(self) -> bool:
        return self._settings.artist_info_enabled

    # ─── Whom a client means ──────────────────────────────────────────────────

    def by_library_artist(self, artist: Mapping[str, Any]) -> ArtistQuery:
        """The query for an artist as Navidrome answers it (with albums)."""
        albums = tuple(
            str(a["name"]) for a in artist.get("album") or [] if a.get("name")
        )
        return ArtistQuery(
            name=str(artist.get("name") or ""),
            albums=albums,
            library=LibraryArtist(
                id=str(artist["id"]),
                name=str(artist.get("name") or ""),
                album_count=int(artist.get("albumCount") or len(albums)),
                mbid=str(artist.get("musicBrainzId") or "") or None,
            ),
        )

    async def by_name(self, name: str, album: str | None = None) -> ArtistQuery:
        """The query for a name, with the albums the library has of it."""
        library = await self.library.by_name(name)
        albums = await self.library.albums(library.id) if library else []
        if album:
            albums.append(album)
        return ArtistQuery(name, tuple(dict.fromkeys(albums)), library=library)

    async def by_mbid(self, mbid: str, name: str = "") -> ArtistQuery:
        """The query for an artist known by id (a similar one, a followed one)."""
        async with self._session_factory() as session:
            artist = await repository.get_artist(session, mbid)
        known = artist.name if artist is not None else name
        library = await self.library.by_mbid(mbid)
        if library is None and known:
            library = await self.library.by_name(known)
        return ArtistQuery(known, mbid=mbid, library=library)

    async def has_page(self, name: str | None) -> bool:
        """Whether there may be something to tell about an artist of this name."""
        if not self.enabled or not name or not is_real_artist(name):
            return False
        answered, mbid = await self.identifier.known(name)
        return mbid is not None or not answered

    async def mbid_of(self, query: ArtistQuery) -> str | None:
        """The artist's MusicBrainz id, looked up when it is not known yet.

        ``None`` when nobody certain has the name, MusicBrainz does not
        answer, or this is switched off.
        """
        if not self.enabled:
            return None
        known = await self._known_mbid(query)
        if known is not None or await self._settled_unknown(query):
            return known
        return await self._identify(query, background=False)

    # ─── The profile ──────────────────────────────────────────────────────────

    async def profile(self, query: ArtistQuery, locale: str) -> dict[str, Any]:
        """What to show about the artist in the reader's language."""
        if not self.enabled:
            return self._view(query, DISABLED)
        mbid = await self._known_mbid(query)
        stored = await self._stored(mbid)
        missing, old = self._due(stored, locale, mbid)
        if mbid is None and await self._settled_unknown(query):
            return self._view(query, UNKNOWN)
        if missing or old or mbid is None:
            task = self._start(query, locale)
            if missing or mbid is None:
                await asyncio.wait({task}, timeout=self._wait)
                mbid = await self._known_mbid(query)
                stored = await self._stored(mbid)
                missing, _ = self._due(stored, locale, mbid)
                if not task.done() and (mbid is None or missing):
                    return self._view(
                        query, PENDING, stored, locale, await self._similar(stored)
                    )
        state = READY if stored.artist is not None else UNKNOWN
        return self._view(query, state, stored, locale, await self._similar(stored))

    async def _known_mbid(self, query: ArtistQuery) -> str | None:
        if query.mbid:
            return query.mbid
        return (await self.identifier.known(query.name))[1]

    async def _settled_unknown(self, query: ArtistQuery) -> bool:
        """Nobody certain has this name, or MusicBrainz just failed on it."""
        answered, mbid = await self.identifier.known(query.name)
        return (answered and mbid is None) or self._recently_failed(query.key, "name")

    async def _stored(self, mbid: str | None) -> _Stored:
        if mbid is None:
            return _Stored()
        async with self._session_factory() as session:
            artist = await repository.get_artist(session, mbid)
            texts = await repository.list_artist_biographies(session, mbid)
        return _Stored(artist, {text.language: text for text in texts})

    def _due(
        self, stored: _Stored, locale: str, mbid: str | None
    ) -> tuple[list[str], list[str]]:
        """The parts never read and the parts read too long ago."""
        if mbid is None:
            return [], []
        artist = stored.artist
        times: dict[str, str | None] = {
            "profile": artist.profile_at if artist else None,
            "similar": artist.similar_at if artist else None,
        }
        if artist is None or artist.profile_at is None or artist.wikidata_id:
            language = self._wanted_language(stored, locale)
            if language is not None:
                row = stored.biographies.get(language)
                times[f"biography:{language}"] = row.fetched_at if row else None
        missing, old = [], []
        for part, read_at in times.items():
            if self._recently_failed(mbid, part):
                continue
            if read_at is None:
                missing.append(part)
            elif self._clock() - stored_time(read_at) > TTL:
                old.append(part)
        return missing, old

    def _wanted_language(self, stored: _Stored, locale: str) -> str | None:
        """The first language not read yet, or the one that is shown."""
        languages = languages_for(locale)
        for language in languages:
            row = stored.biographies.get(language)
            if row is None or row.text:
                return language
        return languages[0]

    async def _similar(self, stored: _Stored) -> list[dict[str, Any]]:
        """The similar artists, those of the library first."""
        artists: list[dict[str, Any]] = []
        for item in (stored.artist.similar if stored.artist else None) or []:
            known = await self.library.by_mbid(item["mbid"])
            known = known or await self.library.by_name(item["name"])
            artists.append({**item, "library_id": known.id if known else None})
        return sorted(artists, key=lambda item: item["library_id"] is None)

    def _view(
        self,
        query: ArtistQuery,
        state: str,
        stored: _Stored | None = None,
        locale: str = "",
        similar: Sequence[dict[str, Any]] = (),
    ) -> dict[str, Any]:
        artist = stored.artist if stored else None
        library = query.library
        return {
            "state": state,
            "name": (library.name if library else None)
            or query.name
            or (artist.name if artist else ""),
            "mbid": artist.mbid if artist else None,
            "library_id": library.id if library else None,
            "albums_in_library": library.album_count if library else 0,
            "genres": list(artist.genres or []) if artist else [],
            "biography": _biography(stored, locale) if stored else None,
            "similar": list(similar),
        }

    # ─── Reading what is due ──────────────────────────────────────────────────

    def _start(
        self, query: ArtistQuery, locale: str, *, background: bool = False
    ) -> asyncio.Task[None]:
        """The task reading this artist; one at a time for a language."""
        key = (query.key, languages_for(locale)[0])
        task = self._running.get(key)
        if task is None:
            task = asyncio.create_task(
                self.refresh(query, locale, background=background),
                name=f"artist:{query.key}",
            )
            self._running[key] = task
            task.add_done_callback(lambda _done: self._running.pop(key, None))
        return task

    async def refresh(
        self, query: ArtistQuery, locale: str, *, background: bool = False
    ) -> None:
        """Identify the artist and read every part that is due; never raises."""
        try:
            mbid = await self._identify(query, background)
            if mbid is None:
                return
            missing, old = self._due(await self._stored(mbid), locale, mbid)
            due = {*missing, *old}
            if "profile" in due:
                await self._part(mbid, "profile", self._read_profile(mbid, background))
            await asyncio.gather(
                self._read_biographies(mbid, locale),
                self._part(mbid, "similar", self._read_similar(mbid))
                if "similar" in due
                else _nothing(),
            )
        except Exception:
            logger.exception("artist %r: the profile was not read", query.name)

    async def _identify(self, query: ArtistQuery, background: bool) -> str | None:
        """Two callers asking about one artist share the search."""
        if query.mbid:
            return query.mbid
        task = self._identifying.get(query.key)
        if task is None:
            task = asyncio.create_task(self._search(query, background))
            self._identifying[query.key] = task
            task.add_done_callback(lambda _: self._identifying.pop(query.key, None))
        return await asyncio.shield(task)

    async def _search(self, query: ArtistQuery, background: bool) -> str | None:
        found: list[str | None] = [None]

        async def identify() -> None:
            found[0] = await self.identifier.identify(
                query.name,
                query.albums,
                tagged_id=query.library.mbid if query.library else None,
                background=background,
            )

        await self._part(query.key, "name", identify())
        return found[0]

    async def _part(self, key: str, part: str, work: Awaitable[None]) -> None:
        """Do one part; a source that fails is left alone for a while."""
        try:
            await work
            self._failed.pop((key, part), None)
        except ExternalServiceError as error:
            self._failed[(key, part)] = self._clock()
            logger.info("artist %s: %s not read: %s", key, part, error)

    def _recently_failed(self, key: str, part: str) -> bool:
        when = self._failed.get((key, part))
        return when is not None and self._clock() - when < RETRY_AFTER

    async def _read_profile(self, mbid: str, background: bool) -> None:
        body = await self._musicbrainz.get(
            f"/artist/{mbid}", {"inc": "genres+url-rels"}, background=background
        )
        if not body.get("id"):
            return
        links = _links(body)
        async with self._session_factory() as session:
            await repository.save_artist(
                session,
                mbid,
                name=str(body.get("name") or ""),
                disambiguation=body.get("disambiguation") or None,
                country=body.get("country") or None,
                genres=_genres(body),
                links=links,
                wikidata_id=_wikidata_id(links),
                profile_at=self._clock().isoformat(),
            )

    async def _read_biographies(self, mbid: str, locale: str) -> None:
        """The reader's language, and English when that has no article."""
        for _language in languages_for(locale):
            stored = await self._stored(mbid)
            wikidata_id = stored.artist.wikidata_id if stored.artist else None
            missing, old = self._due(stored, locale, mbid)
            part = next((p for p in missing + old if p.startswith("biography:")), None)
            if wikidata_id is None or part is None:
                return
            language = part.partition(":")[2]
            await self._part(mbid, part, self._read_text(mbid, wikidata_id, language))

    async def _read_text(self, mbid: str, wikidata_id: str, language: str) -> None:
        found = await read_biography(self.api, wikidata_id, language)
        async with self._session_factory() as session:
            await repository.save_artist_biography(
                session,
                mbid,
                language,
                text=found.text if found else None,
                url=found.url if found else None,
                fetched_at=self._clock().isoformat(),
            )

    async def _read_similar(self, mbid: str) -> None:
        found = await read_similar(
            self.api, mbid, self._settings.similar_artists_algorithm
        )
        async with self._session_factory() as session:
            if await repository.get_artist(session, mbid) is not None:
                await repository.save_artist(
                    session,
                    mbid,
                    similar=found,
                    similar_at=self._clock().isoformat(),
                )

    # ─── Newly imported artists ───────────────────────────────────────────────

    def remember(self, name: str | None, album: str | None = None) -> None:
        """An album was imported: read about its artist when there is time."""
        self.library.forget()
        if self.enabled and name and is_real_artist(name):
            self._imported.put_nowait((name, album))

    async def run(self) -> None:
        """The background queue (a supervisor task): one artist at a time."""
        locale = default_locale(self._settings)
        while True:
            name, album = await self._imported.get()
            try:
                async with self._session_factory() as session:
                    await repository.forget_unknown_artist(session, fold(name))
                query = await self.by_name(name, album)
                # wait(), not await: a cancellation meant for this loop must
                # not be handed to the reading task, which may swallow it
                await asyncio.wait({self._start(query, locale, background=True)})
            except Exception:
                logger.exception("artist %r was not looked up", name)

    async def stop(self) -> None:
        """Cancel what is being read."""
        tasks = [*self._running.values(), *self._identifying.values()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def _nothing() -> None:
    return None


def _genres(artist: Mapping[str, Any]) -> list[str]:
    voted = [g for g in artist.get("genres") or [] if int(g.get("count") or 0) > 0]
    voted.sort(key=lambda g: (-int(g["count"]), str(g["name"])))
    return [str(g["name"]) for g in voted[:MAX_GENRES]]


def _links(artist: Mapping[str, Any]) -> list[str]:
    urls = (
        (relation.get("url") or {}).get("resource")
        for relation in artist.get("relations") or []
        if not relation.get("ended")
    )
    return [str(url) for url in dict.fromkeys(urls) if url]


def _wikidata_id(links: Sequence[str]) -> str | None:
    for link in links:
        if "wikidata.org/" in link:
            return link.rstrip("/").rsplit("/", 1)[-1]
    return None


def _biography(stored: _Stored, locale: str) -> dict[str, Any] | None:
    for language in languages_for(locale):
        row = stored.biographies.get(language)
        if row is not None and row.text:
            return {
                "text": row.text,
                "language": language,
                "url": row.url,
                "license": LICENSE,
            }
    return None
