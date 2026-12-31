"""Requests to the open databases that need no account."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

import httpx

from app.core.errors import ExternalServiceError
from app.core.musicbrainz_client import DEFAULT_CONTACT, USER_AGENT

_TIMEOUT = 15.0
_ATTEMPTS = 2
_MAX_PAUSE = 5.0
_BUSY = frozenset({429, 502, 503, 504})


class OpenApi:
    """JSON answers with a contact in the ``User-Agent`` and one more attempt."""

    def __init__(self, http_client: httpx.AsyncClient, contact: str = "") -> None:
        self._http = http_client
        self._headers = {
            "User-Agent": USER_AGENT.format(contact=contact.strip() or DEFAULT_CONTACT),
            "Accept": "application/json",
        }

    async def get(
        self,
        url: str,
        params: Mapping[str, Any],
        *,
        attempts: int = _ATTEMPTS,
        timeout: float = _TIMEOUT,
    ) -> Any:
        """The decoded answer.

        Raises:
            ExternalServiceError: no answer, an error status or not JSON.
        """
        return await self._ask(
            "GET", url, attempts=attempts, timeout=timeout, params=params
        )

    async def post(
        self,
        url: str,
        body: Any,
        *,
        attempts: int = _ATTEMPTS,
        timeout: float = _TIMEOUT,
    ) -> Any:
        """The decoded answer to a question sent as JSON; raises like ``get``."""
        return await self._ask(
            "POST", url, attempts=attempts, timeout=timeout, json=body
        )

    async def _ask(
        self, method: str, url: str, *, attempts: int, timeout: float, **content: Any
    ) -> Any:
        host = httpx.URL(url).host
        for attempt in range(1, attempts + 1):
            last = attempt == attempts
            try:
                response = await self._http.request(
                    method, url, headers=self._headers, timeout=timeout, **content
                )
            except httpx.HTTPError as error:
                if last:
                    raise ExternalServiceError(
                        f"{host} request failed: {error!r}"
                    ) from error
                await asyncio.sleep(1.0)
                continue
            if response.status_code in _BUSY and not last:
                await asyncio.sleep(_pause(response))
                continue
            if response.status_code != httpx.codes.OK:
                raise ExternalServiceError(
                    f"{host} returned HTTP {response.status_code}"
                )
            try:
                return response.json()
            except ValueError as error:
                raise ExternalServiceError(f"{host} did not answer in JSON") from error
        raise AssertionError("unreachable")


def _pause(response: httpx.Response) -> float:
    try:
        seconds = float(response.headers.get("retry-after", "1"))
    except ValueError:
        seconds = 1.0
    return min(max(seconds, 0.0), _MAX_PAUSE)
