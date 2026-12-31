"""Name recordings by their sound.

For files that neither tags nor names name: ffmpeg makes the fingerprint,
AcoustID knows which recording has it, MusicBrainz on which releases it came
out. The files of a folder are looked at together: the release that has most
of them is the album. Without ``ACOUSTID_API_KEY`` nothing is asked.
"""

from __future__ import annotations

import asyncio
import logging
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import httpx

from app.core.errors import ExternalServiceError
from app.core.musicbrainz_client import MusicBrainzClient, RequestLimiter
from app.inbox.albums import IncomingTrack
from app.library.names import names_match

logger = logging.getLogger(__name__)

LOOKUP_URL = "https://api.acoustid.org/v2/lookup"
MIN_SCORE = 0.8
# AcoustID allows three requests a second
_INTERVAL_SECONDS = 0.35
_TIMEOUT = 15.0
# what fingerprints are made of; the database has them of the same length
_FINGERPRINT_SECONDS = 120
_FFMPEG_TIMEOUT = 120.0
_AT_ONCE = 4
_REMEMBERED = 5000
_INCLUDE = "artist-credits+releases+media+release-groups+isrcs"


@dataclass(frozen=True)
class Release:
    """A release a recording is on, and its place there."""

    id: str
    title: str
    artist: str
    official: bool
    # an album that is no compilation, live recording or remix
    plain_album: bool
    date: str
    track_number: int | None
    disc_number: int | None


@dataclass(frozen=True)
class Recording:
    title: str
    artist: str
    isrc: str | None
    releases: tuple[Release, ...]


class SoundRecognizer:
    """Fills in what tags and names do not tell; everything else stays."""

    def __init__(
        self,
        http_client: httpx.AsyncClient,
        musicbrainz: MusicBrainzClient,
        api_key: str = "",
        user_key: str = "",
        *,
        limiter: RequestLimiter | None = None,
    ) -> None:
        self._http = http_client
        self._musicbrainz = musicbrainz
        self._api_key = api_key.strip()
        self._user_key = user_key.strip()
        self._limiter = limiter or RequestLimiter(_INTERVAL_SECONDS)
        # a check and the import after it ask only once
        self._known: dict[tuple[str, int], Recording | None] = {}
        # why nothing could be asked the last time
        self.problem: str | None = None

    @property
    def enabled(self) -> bool:
        return bool(self._api_key)

    async def identify(self, tracks: list[IncomingTrack]) -> list[IncomingTrack]:
        """The files of one folder with what their sound tells, in their order."""
        if not self.enabled:
            return tracks
        self.problem = None
        limit = asyncio.Semaphore(_AT_ONCE)

        async def one(track: IncomingTrack) -> Recording | None:
            async with limit:
                return await self._recording(track)

        heard = await asyncio.gather(*(one(track) for track in tracks))
        return with_releases(tracks, heard)

    async def _recording(self, track: IncomingTrack) -> Recording | None:
        try:
            key = (str(track.path), track.path.stat().st_mtime_ns)
        except OSError:
            return None
        if key in self._known:
            return self._known[key]
        if self.problem is not None:
            return None  # the service just refused; the next folder tries again
        try:
            recording = await self._ask(track)
        except (ExternalServiceError, httpx.HTTPError, ValueError) as error:
            self.problem = str(error) or type(error).__name__
            logger.warning("recognition by sound failed: %s", self.problem)
            return None
        if len(self._known) >= _REMEMBERED:
            self._known.clear()
        self._known[key] = recording
        return recording

    async def _ask(self, track: IncomingTrack) -> Recording | None:
        fingerprint = await make_fingerprint(track.path)
        if fingerprint is None or track.duration <= 0:
            return None
        found = await self._lookup(fingerprint, track.duration)
        if found is None:
            return None
        body = await self._musicbrainz.get(
            f"/recording/{found}", {"inc": _INCLUDE}, background=True
        )
        return read_recording(body)

    async def _lookup(self, fingerprint: str, duration: int) -> str | None:
        """The id of the recording that sounds like this."""
        await self._limiter.wait(background=True)
        form = {
            "format": "json",
            "client": self._api_key,
            "duration": str(duration),
            "fingerprint": fingerprint,
            "meta": "recordingids sources",
        }
        if self._user_key:
            form["user"] = self._user_key
        # in the body: the keys must not end up in a log of addresses
        response = await self._http.post(LOOKUP_URL, data=form, timeout=_TIMEOUT)
        try:
            body = response.json()
        except ValueError as error:
            raise ExternalServiceError(
                f"AcoustID answered HTTP {response.status_code}"
            ) from error
        if body.get("status") != "ok":
            reason = (body.get("error") or {}).get("message") or "no reason given"
            raise ExternalServiceError(f"AcoustID refused: {reason}")
        return best_recording(body)


async def make_fingerprint(path: Path) -> str | None:
    """The fingerprint AcoustID compares; ``None`` when there is none."""
    process = await asyncio.create_subprocess_exec(
        "ffmpeg", "-nostdin", "-v", "error", "-t", str(_FINGERPRINT_SECONDS),
        "-i", str(path), "-map", "0:a:0",
        "-f", "chromaprint", "-fp_format", "base64", "-",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )  # fmt: skip
    try:
        output, _ = await asyncio.wait_for(process.communicate(), _FFMPEG_TIMEOUT)
    except TimeoutError:
        logger.warning("inbox: no fingerprint of %s: ffmpeg takes too long", path)
        return None
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    text = output.decode("ascii", errors="ignore").strip()
    return text if process.returncode == 0 and text else None


# ─── Reading the answers ──────────────────────────────────────────────────────


def best_recording(body: dict[str, Any]) -> str | None:
    """The recording most people sent this sound for."""
    results = [
        result
        for result in body.get("results") or []
        if float(result.get("score") or 0) >= MIN_SCORE and result.get("recordings")
    ]
    if not results:
        return None
    best = max(results, key=lambda result: float(result["score"]))
    recording = max(best["recordings"], key=lambda one: int(one.get("sources") or 0))
    return recording.get("id")


def read_recording(body: dict[str, Any]) -> Recording | None:
    """MusicBrainz's JSON of a recording."""
    title, artist = body.get("title"), _credit(body)
    if not title or not artist:
        return None
    isrcs = body.get("isrcs") or []
    return Recording(
        title=title,
        artist=artist,
        isrc=isrcs[0] if len(isrcs) == 1 else None,
        releases=tuple(_releases(body, artist)),
    )


def _releases(body: dict[str, Any], artist: str) -> Iterator[Release]:
    for release in body.get("releases") or []:
        group = release.get("release-group") or {}
        medium = next(iter(release.get("media") or []), {})
        track = next(iter(medium.get("tracks") or []), {})
        if not release.get("id") or not release.get("title"):
            continue
        yield Release(
            id=release["id"],
            title=release["title"],
            artist=_credit(release) or artist,
            official=release.get("status") == "Official",
            plain_album=group.get("primary-type") in ("Album", "EP")
            and not group.get("secondary-types"),
            date=release.get("date") or "9999",
            track_number=track.get("position"),
            disc_number=medium.get("position"),
        )


def _credit(entity: dict[str, Any]) -> str:
    credits = entity.get("artist-credit") or []
    # joined as they are: the phrase between two names has its own spaces
    return "".join(
        f"{credit.get('name') or ''}{credit.get('joinphrase') or ''}"
        for credit in credits
    ).strip()


def with_releases(
    tracks: list[IncomingTrack], heard: Iterable[Recording | None]
) -> list[IncomingTrack]:
    """Fill in recordings, each with the release that has most of the files."""
    pairs = list(zip(tracks, heard, strict=True))
    counts = Counter(
        release_id
        for _, recording in pairs
        if recording is not None
        for release_id in {release.id for release in recording.releases}
    )

    def rank(release: Release) -> tuple[Any, ...]:
        return (
            -counts[release.id],
            not release.official,
            not release.plain_album,
            release.date,
            release.id,
        )

    done = []
    for track, recording in pairs:
        if recording is None:
            done.append(track)
            continue
        releases = list(recording.releases)
        if track.album is not None:  # the folder's album is this one
            releases = [r for r in releases if names_match(r.title, track.album)]
        release = min(releases, key=rank, default=None)
        done.append(_filled(track, recording, release))
    return done


def _filled(
    track: IncomingTrack, recording: Recording, release: Release | None
) -> IncomingTrack:
    filled = replace(
        track,
        title=track.title or recording.title,
        artist=track.artist or recording.artist,
        isrc=track.isrc or recording.isrc,
    )
    if release is None:
        return filled
    return replace(
        filled,
        album=track.album or release.title,
        album_artist=track.album_artist or release.artist,
        track_number=track.track_number or release.track_number,
        disc_number=track.disc_number or release.disc_number,
    )
