"""Tracks people hear together with one, from ListenBrainz.

The data set of ListenBrainz Labs answers for the recording people listen to
most and for no other one of the same song. So when the recording named by
the file's tags has no neighbours, MusicBrainz is searched for every recording
of that title, and the Labs are asked about all of them in one question.

The answer is stored for :data:`TTL`; an old one is returned at once and
replaced in the background. One task reads a track; nobody waits for it.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, NamedTuple

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.artists.identity import ArtistIdentifier, is_mbid, is_real_artist
from app.artists.open_api import OpenApi
from app.core.errors import ExternalServiceError
from app.core.musicbrainz_client import MusicBrainzClient, quote
from app.db import repository
from app.library.lookup import first_artist, plain_title, same_track
from app.library.names import fold, names_match

logger = logging.getLogger(__name__)

LABS = "https://labs.api.listenbrainz.org/similar-recordings/json"
COVER = "https://coverartarchive.org/release/{cover}-250.jpg"
TTL = timedelta(days=90)
EMPTY_TTL = timedelta(days=14)
RETRY_AFTER = timedelta(minutes=15)
# as many as MusicBrainz gives at once: a famous song has a hundred recordings
# of one score, and the one people listen to may be any of them
MAX_CANDIDATES = 100
MAX_SIMILAR = 20
MAX_PER_ARTIST = 3

READY = "ready"
PENDING = "pending"
FAILED = "failed"
OFF = "off"

# the Labs compute an answer nobody asked for lately, which takes a while
_LABS_TIMEOUT = 20.0
_BRACKETS = re.compile(r"\s*[(\[][^)\]]*[)\]]|\s+[-–—]\s.*$")


class TrackQuery(NamedTuple):
    """The track as the library names it."""

    artist: str
    title: str
    recording_id: str | None = None

    @property
    def key(self) -> str:
        return f"{fold(self.artist)}\n{fold(self.title)}"

    @property
    def pair(self) -> tuple[str, str]:
        return self.artist, self.title


class SimilarTracksService:
    """Reads, keeps and refreshes the neighbours of tracks."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        api: OpenApi,
        musicbrainz: MusicBrainzClient,
        identifier: ArtistIdentifier,
        *,
        algorithm: str,
        enabled: bool = True,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._session_factory = session_factory
        self._api = api
        self._musicbrainz = musicbrainz
        self._identifier = identifier
        self._algorithm = algorithm
        self._enabled = enabled
        self._clock = clock
        self._running: dict[str, asyncio.Task[None]] = {}
        self._failed: dict[str, datetime] = {}

    async def of(self, track: TrackQuery) -> tuple[str, list[dict[str, Any]]]:
        """``(state, [{"artist", "title", "cover_url"}])``, the closest first."""
        if not self._enabled:
            return OFF, []
        if not is_real_artist(track.artist) or not fold(track.title):
            return READY, []
        async with self._session_factory() as session:
            stored = await repository.get_similar_tracks(session, track.key)
        if stored is None or self._is_old(stored.items, stored.fetched_at):
            if not self._recently_failed(track.key):
                self._start(track)
            elif stored is None:
                return FAILED, []
        if stored is None:
            return PENDING, []
        return READY, [_view(item) for item in stored.items]

    async def stop(self) -> None:
        """Cancel what is being read."""
        tasks = list(self._running.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def _is_old(self, items: Sequence[Any], fetched_at: str) -> bool:
        when = datetime.fromisoformat(fetched_at)
        when = when if when.tzinfo else when.replace(tzinfo=UTC)
        return self._clock() - when > (TTL if items else EMPTY_TTL)

    def _recently_failed(self, key: str) -> bool:
        when = self._failed.get(key)
        if when is not None and self._clock() - when >= RETRY_AFTER:
            del self._failed[key]
            return False
        return when is not None

    # ─── Reading ──────────────────────────────────────────────────────────────

    def _start(self, track: TrackQuery) -> None:
        if track.key in self._running:
            return
        task = asyncio.create_task(self._refresh(track), name="similar-tracks")
        self._running[track.key] = task
        task.add_done_callback(lambda _done: self._running.pop(track.key, None))

    async def _refresh(self, track: TrackQuery) -> None:
        """Read and store the neighbours; never raises."""
        try:
            found = await self._read(track)
            async with self._session_factory() as session:
                await repository.save_similar_tracks(
                    session, track.key, found, fetched_at=self._clock().isoformat()
                )
        except ExternalServiceError as error:
            self._failed[track.key] = self._clock()
            logger.info("similar tracks of %r not read: %s", track.pair, error)
        except Exception:
            self._failed[track.key] = self._clock()
            logger.exception("similar tracks of %r not read", track.pair)

    async def _read(self, track: TrackQuery) -> list[dict[str, Any]]:
        tagged = track.recording_id
        if tagged and is_mbid(tagged):
            found = merge(await self._ask([tagged]), track.pair)
            if found:
                return found
        candidates = await self._recordings(track)
        if not candidates or candidates == [tagged]:
            return []
        return merge(await self._ask(candidates), track.pair)

    async def _recordings(self, track: TrackQuery) -> list[str]:
        """Every recording of this title by this artist MusicBrainz knows."""
        name = first_artist(track.artist)
        _, mbid = await self._identifier.known(name)
        artist = f"arid:{mbid}" if mbid else f"artist:{quote(name)}"
        title = plain_title(track.title)
        body = await self._musicbrainz.get(
            "/recording",
            {
                "query": f"recording:{quote(title)} AND {artist}",
                "limit": MAX_CANDIDATES,
            },
            background=True,
        )
        return [
            str(recording["id"])
            for recording in body.get("recordings") or []
            if recording.get("id") and _is_same(recording, track, by_id=bool(mbid))
        ]

    async def _ask(self, recordings: Sequence[str]) -> list[Mapping[str, Any]]:
        question = [{"recording_mbids": recordings, "algorithm": self._algorithm}]
        found = await self._api.post(LABS, question, timeout=_LABS_TIMEOUT)
        if not isinstance(found, list):
            raise ExternalServiceError("similar tracks: an unexpected answer")
        return [item for item in found if isinstance(item, Mapping)]


def merge(
    found: Sequence[Mapping[str, Any]], own: tuple[str, str]
) -> list[dict[str, Any]]:
    """One item per song, the best score first, without the track itself."""
    songs: dict[tuple[str, str], dict[str, Any]] = {}
    for hit in sorted(found, key=lambda item: -float(item.get("score") or 0)):
        artist = str(hit.get("artist_credit_name") or "")
        title = str(hit.get("recording_name") or "")
        key = fold(artist), fold(plain_title(title))
        if not all(key) or key in songs or _is_version(own, (artist, title)):
            continue
        release, image = hit.get("caa_release_mbid"), hit.get("caa_id")
        songs[key] = {
            "artist": artist,
            "title": title,
            "recording_id": hit.get("recording_mbid"),
            "cover": f"{release}/{image}" if release and image else None,
        }
    chosen: list[dict[str, Any]] = []
    per_artist: Counter[str] = Counter()
    for item in songs.values():
        artist = fold(first_artist(item["artist"]))
        if per_artist[artist] < MAX_PER_ARTIST:
            per_artist[artist] += 1
            chosen.append(item)
    return chosen[:MAX_SIMILAR]


def _is_version(own: tuple[str, str], other: tuple[str, str]) -> bool:
    """The same song, also live, remastered or remixed."""
    return same_track((own[0], _bare(own[1])), (other[0], _bare(other[1])))


def _bare(title: str) -> str:
    return _BRACKETS.sub("", title).strip() or title


def _is_same(recording: Mapping[str, Any], track: TrackQuery, *, by_id: bool) -> bool:
    title = str(recording.get("title") or "")
    if by_id:
        return names_match(plain_title(title), plain_title(track.title))
    credit = "".join(
        f"{part.get('name') or ''}{part.get('joinphrase') or ''}"
        for part in recording.get("artist-credit") or []
    )
    return same_track((credit, title), track.pair)


def _view(item: Mapping[str, Any]) -> dict[str, Any]:
    cover = item.get("cover")
    return {
        "artist": item["artist"],
        "title": item["title"],
        "cover_url": COVER.format(cover=cover) if cover else None,
    }
