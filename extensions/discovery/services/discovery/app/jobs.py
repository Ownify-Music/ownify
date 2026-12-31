"""The actions of the module: what a selection starts from, and its end."""

from __future__ import annotations

import asyncio
import logging
from collections import Counter
from collections.abc import Awaitable, Callable, Iterable
from typing import Any

from app.core_client import CoreClient, CoreError, JobOverError
from app.manifest import (
    DEFAULT_DISTANCE,
    DEFAULT_PICKS,
    FEWEST_PICKS,
    MOST_PICKS,
)
from app.names import key
from app.proposals import Pair
from app.selection import SelectionError, Selector, Wish
from app.texts import text

logger = logging.getLogger(__name__)

# what to look at when nothing much was played this week
PERIODS = (7, 30)
_ENOUGH = 5
_MOST_BASIS = 15
_ONE_ARTIST = 3
MOST_NAMED = 10

Basis = tuple[str, list[Pair]]


class BadCallError(Exception):
    """The call makes no sense; nothing was started."""


def _named(tracks: Iterable[dict[str, Any]], artist: str | None = None) -> list[Pair]:
    pairs = [
        (
            str(t.get("artist") or artist or "").strip(),
            str(t.get("title") or "").strip(),
        )
        for t in tracks
    ]
    return [pair for pair in pairs if all(pair)]


def _varied(pairs: list[Pair]) -> list[Pair]:
    """The first of the tracks, no more than a few by one artist."""
    artists: Counter[str] = Counter()
    found = []
    for pair in pairs:
        name = key(pair[0], "")[0]
        if artists[name] < _ONE_ARTIST:
            artists[name] += 1
            found.append(pair)
    return found[:_MOST_BASIS]


class JobRunner:
    """Runs the actions in the background and reports their ends."""

    def __init__(self, core: CoreClient, selector: Selector) -> None:
        self._core = core
        self._selector = selector
        self._running: set[asyncio.Task[None]] = set()

    def start(self, action: str, call: dict[str, Any]) -> None:
        """Begin ``pick`` or ``similar``.

        Raises:
            BadCallError: its parameters or its target are wrong.
        """
        basis = self._similar(call) if action == "similar" else self._pick(call)
        task = asyncio.create_task(self._run(action, call, basis))
        self._running.add(task)
        task.add_done_callback(self._running.discard)

    async def stop(self) -> None:
        """Give up what still runs; the backend notices by its deadline."""
        for task in self._running:
            task.cancel()
        await asyncio.gather(*self._running, return_exceptions=True)

    # --- what to start from -------------------------------------------------

    def _similar(self, call: dict[str, Any]) -> Callable[[], Awaitable[Basis]]:
        target = call.get("target")
        if not target:
            raise BadCallError("similar needs a target")
        artist = target.get("artist")
        name = target.get("title") or target.get("album")
        tracks = _named(target.get("tracks") or [], artist)
        if target.get("title") and artist:
            tracks = [(artist, target["title"])]

        async def basis() -> Basis:
            return " — ".join(part for part in (artist, name) if part), tracks

        return basis

    def _pick(self, call: dict[str, Any]) -> Callable[[], Awaitable[Basis]]:
        params = call.get("params") or {}
        basis = params.get("basis", "recent")
        if basis == "recent":
            return self._recent
        if basis == "album" and isinstance(params.get("album_id"), str):
            return lambda: self._album(params["album_id"])
        if basis == "tracks" and isinstance(params.get("tracks"), list):
            named = _named(t for t in params["tracks"] if isinstance(t, dict))
            if named:
                return lambda: self._tracks(named[:MOST_NAMED])
        raise BadCallError("unknown basis")

    async def _recent(self) -> Basis:
        played: list[Pair] = []
        for days in PERIODS:
            played = _named(await self._core.played(days))
            if len(played) >= _ENOUGH:
                break
        if not played:
            raise SelectionError("nothing-played")
        return "", _varied(played)

    async def _album(self, album_id: str) -> Basis:
        album = await self._core.album(album_id)
        names = (album.get("artist"), album.get("name"))
        return (
            " — ".join(name for name in names if name),
            _named(album.get("tracks") or [], album.get("artist")),
        )

    async def _tracks(self, named: list[Pair]) -> Basis:
        return ", ".join(f"{artist} — {title}" for artist, title in named), named

    # --- a job --------------------------------------------------------------

    async def _run(
        self,
        action: str,
        call: dict[str, Any],
        find_basis: Callable[[], Awaitable[Basis]],
    ) -> None:
        job_id, locale = call["job_id"], call["locale"]

        async def tell(percent: int, text_id: str) -> None:
            await self._core.progress(job_id, percent, text(text_id, locale))

        try:
            end = await self._make(action, call, find_basis, tell)
        except JobOverError:
            logger.info("job %s is not waited for any more", job_id)
            return
        except SelectionError as error:
            end = _failure(error.text_id, locale)
        except CoreError as error:
            logger.warning("job %s: %s", job_id, error)
            end = _failure("library-failed", locale)
        except Exception:
            logger.exception("job %s failed", job_id)
            end = {"error": {"message": ""}}
        await self._core.finish(job_id, end)

    async def _make(
        self,
        action: str,
        call: dict[str, Any],
        find_basis: Callable[[], Awaitable[Basis]],
        tell: Callable[[int, str], Awaitable[None]],
    ) -> dict[str, Any]:
        about, basis = await find_basis()
        if not basis:
            raise SelectionError("no-names")
        settings = call.get("settings") or {}
        locale = call["locale"]
        count = int(settings.get("picks", DEFAULT_PICKS))
        picks = await self._selector.select(
            Wish(
                basis=basis[:_MOST_BASIS],
                shown=await self._shown(call["job_id"]),
                count=min(max(count, FEWEST_PICKS), MOST_PICKS),
                distance=str(settings.get("distance", DEFAULT_DISTANCE)),
                language=text("language", locale),
            ),
            tell,
        )
        result: dict[str, Any] = {
            "data": {"about": about[:300], "picks": [pick.as_dict() for pick in picks]}
        }
        if action == "similar":
            result["message"] = "\n\n".join(
                f"{p.track.artist[:80]} — {p.track.title[:80]}\n{p.reason}"
                for p in picks
            )
            result["open"] = {"path": f"/radar?job={call['job_id']}"}
        return {"result": result}

    async def _shown(self, job_id: str) -> list[Pair]:
        """The picks of the last selections; none when they cannot be read."""
        try:
            results = await self._core.previous(job_id)
        except CoreError as error:
            logger.warning("job %s: earlier picks: %s", job_id, error)
            return []
        return [
            pair
            for result in reversed(results)
            for pair in _named((result.get("data") or {}).get("picks") or [])
        ]


def _failure(text_id: str, locale: str) -> dict[str, Any]:
    return {"error": {"message": text(text_id, locale)}}
