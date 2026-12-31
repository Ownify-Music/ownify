"""The calls to the backend: reports about jobs, the language model, the library."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

TOKEN_HEADER = "X-Extension-Token"
_TIMEOUT = 20.0
# the model may think for minutes; the backend has a deadline of its own
_LLM_TIMEOUT = 280.0
_END_ATTEMPTS = 4


class CoreError(Exception):
    """The backend refuses a call or does not answer; ``status`` if it did."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class JobOverError(Exception):
    """The backend no longer waits for this job."""


class CoreClient:
    """The backend's services for containers."""

    def __init__(self, http: httpx.AsyncClient, url: str, token: str) -> None:
        self._http = http
        self._url = f"{url.rstrip('/')}/api/v1/extension"
        self._headers = {TOKEN_HEADER: token}

    async def progress(self, job_id: str, percent: int, note: str) -> None:
        """Say how far a job is; a lost report does not matter.

        Raises:
            JobOverError: nobody waits for the job any more.
        """
        try:
            await self._report(job_id, {"progress": percent, "note": note})
        except CoreError as error:
            logger.warning("job %s: progress not reported: %s", job_id, error)

    async def finish(self, job_id: str, end: dict[str, Any]) -> None:
        """Report the result or the failure of a job, again if need be."""
        for attempt in range(_END_ATTEMPTS):
            try:
                await self._report(job_id, end)
                return
            except JobOverError:
                return
            except CoreError as error:
                logger.warning("job %s: end not reported: %s", job_id, error)
                await asyncio.sleep(2**attempt)

    async def _report(self, job_id: str, body: dict[str, Any]) -> None:
        try:
            await self._call("POST", f"/jobs/{job_id}", body)
        except CoreError as error:
            if error.status in (404, 409):
                raise JobOverError(job_id) from None
            raise

    async def previous(self, job_id: str) -> list[dict[str, Any]]:
        """Results of the user's earlier jobs of the same action."""
        return (await self._call("GET", f"/jobs/{job_id}/previous"))["results"]

    async def ask(
        self, system: str, user: str, temperature: float, max_tokens: int
    ) -> str:
        """One request to the language model."""
        body = {
            "system": system,
            "user": user,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        return (await self._call("POST", "/llm", body, _LLM_TIMEOUT))["text"]

    async def played(self, days: int) -> list[dict[str, Any]]:
        """Tracks played within the last days, the most played first."""
        answer = await self._call("GET", f"/library/played?days={days}&limit=50")
        return answer["tracks"]

    async def album(self, album_id: str) -> dict[str, Any]:
        path = httpx.URL("http://x").copy_with(path=f"/{album_id}").raw_path.decode()
        return await self._call("GET", f"/library/albums{path}")

    async def owned(self, tracks: list[tuple[str, str]]) -> list[str | None]:
        """For every (artist, title) the album of the library that has it."""
        body = {"tracks": [{"artist": a[:300], "title": t[:300]} for a, t in tracks]}
        return (await self._call("POST", "/library/lookup", body))["found"]

    async def _call(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        timeout: float = _TIMEOUT,
    ) -> Any:
        try:
            response = await self._http.request(
                method,
                f"{self._url}{path}",
                headers=self._headers,
                json=body,
                timeout=timeout,
            )
        except httpx.HTTPError as error:
            raise CoreError(f"{path}: {error or type(error).__name__}") from None
        if response.status_code >= 300:
            raise CoreError(
                f"{path} answered {response.status_code}", response.status_code
            )
        return response.json() if response.content else None
