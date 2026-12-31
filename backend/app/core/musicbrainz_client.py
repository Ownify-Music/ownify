"""MusicBrainz web service (WS/2, JSON): one limiter, retries, a contact.

MusicBrainz asks clients for at most one request per second and a
``User-Agent`` with a contact. Every caller of the process shares one
:class:`RequestLimiter` (one call per 1.1 s, a margin over the limit), and a
person waiting for an answer goes before background work. The service often
answers ``503``: that, a broken connection and a timeout are retried, up to
three attempts in all, after ``Retry-After`` (at most 10 s).
"""

from __future__ import annotations

import asyncio
import re
import time
from collections import deque
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

import httpx

from app.core.errors import ExternalServiceError

API_BASE = "https://musicbrainz.org/ws/2"
USER_AGENT = "Ownify/1.0 ( {contact} )"
DEFAULT_CONTACT = "https://github.com/Ownify-Music/ownify"
MAX_ATTEMPTS = 3
_TIMEOUT = 15.0
_INTERVAL_SECONDS = 1.1
_MAX_RETRY_AFTER_SECONDS = 10.0
_LUCENE_SPECIAL = re.compile(r'([+\-&|!(){}\[\]^"~*?:\\/])')


class RequestLimiter:
    """At most one call per ``interval`` seconds, across every caller."""

    def __init__(
        self,
        interval: float = _INTERVAL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
    ) -> None:
        self._interval = interval
        self._clock = clock
        self._sleep = sleep
        self._busy = False
        self._interactive: deque[asyncio.Future[None]] = deque()
        self._background: deque[asyncio.Future[None]] = deque()
        self._next = 0.0

    async def wait(self, *, background: bool = False) -> None:
        """Return when the caller may send its request."""
        await self._take_turn(self._background if background else self._interactive)
        try:
            delay = self._next - self._clock()
            if delay > 0:
                await self._sleep(delay)
            self._next = max(self._clock(), self._next) + self._interval
        finally:
            self._pass_on()

    async def _take_turn(self, queue: deque[asyncio.Future[None]]) -> None:
        if not self._busy:
            self._busy = True
            return
        turn = asyncio.get_running_loop().create_future()
        queue.append(turn)
        try:
            await turn
        except asyncio.CancelledError:
            if turn.done() and not turn.cancelled():
                self._pass_on()  # the turn came together with the cancellation
            raise

    def _pass_on(self) -> None:
        for queue in (self._interactive, self._background):
            while queue:
                turn = queue.popleft()
                if not turn.done():
                    turn.set_result(None)
                    return
        self._busy = False


# one limiter for the whole process: MusicBrainz counts per client address
PROCESS_LIMITER = RequestLimiter()


def quote(value: str) -> str:
    """``value`` as a phrase of a search query."""
    return '"' + _LUCENE_SPECIAL.sub(r"\\\1", value) + '"'


class MusicBrainzClient:
    """``GET`` requests to MusicBrainz as JSON."""

    def __init__(
        self,
        http_client: httpx.AsyncClient,
        contact: str = "",
        *,
        limiter: RequestLimiter = PROCESS_LIMITER,
        base_url: str = API_BASE,
        sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
    ) -> None:
        self._http = http_client
        self._headers = {
            "User-Agent": USER_AGENT.format(contact=contact.strip() or DEFAULT_CONTACT),
            "Accept": "application/json",
        }
        self._limiter = limiter
        self._base = base_url.rstrip("/")
        self._sleep = sleep

    async def get(
        self, path: str, params: Mapping[str, Any], *, background: bool = False
    ) -> dict[str, Any]:
        """The answer's JSON object; ``{}`` for an entity that does not exist.

        Raises:
            ExternalServiceError: no usable answer after every attempt.
        """
        for attempt in range(1, MAX_ATTEMPTS + 1):
            last = attempt == MAX_ATTEMPTS
            await self._limiter.wait(background=background)
            try:
                response = await self._send(path, params)
            except httpx.HTTPError as error:
                if last:
                    raise ExternalServiceError(
                        f"MusicBrainz request failed: {error!r}"
                    ) from error
                await self._sleep(1.0)
                continue
            if response.status_code != 503 or last:
                return _body(response, path)
            await self._sleep(_retry_after(response))
        raise AssertionError("unreachable")

    async def search_artists(
        self, name: str, limit: int = 5, *, background: bool = False
    ) -> list[dict[str, Any]]:
        """Artists named or aliased ``name``, best score first.

        Each result is MusicBrainz's artist JSON: ``id``, ``score``, ``name``,
        ``sort-name`` and ``aliases`` (``[{"name": …}]``).
        """
        query = f"artist:{quote(name)} OR alias:{quote(name)}"
        body = await self.get(
            "/artist", {"query": query, "limit": min(limit, 25)}, background=background
        )
        return [a for a in body.get("artists") or [] if isinstance(a, dict)]

    async def _send(self, path: str, params: Mapping[str, Any]) -> httpx.Response:
        return await self._http.get(
            f"{self._base}{path}",
            params={**params, "fmt": "json"},
            headers=self._headers,
            timeout=_TIMEOUT,
        )


def _body(response: httpx.Response, path: str) -> dict[str, Any]:
    if response.status_code == 404:
        return {}
    if response.status_code >= 400:
        raise ExternalServiceError(
            f"MusicBrainz returned HTTP {response.status_code}",
            details={"status_code": response.status_code, "path": path},
        )
    try:
        body = response.json()
    except ValueError as error:
        raise ExternalServiceError("MusicBrainz did not answer in JSON") from error
    return body if isinstance(body, dict) else {}


def _retry_after(response: httpx.Response) -> float:
    """Seconds to wait before retrying a ``503`` (``Retry-After``, capped)."""
    try:
        seconds = float(response.headers.get("retry-after", "1"))
    except ValueError:
        seconds = 1.0
    return min(max(seconds, 0.0), _MAX_RETRY_AFTER_SECONDS)
