"""The calls to the backend: reports about jobs, lyrics and files."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

TOKEN_HEADER = "X-Extension-Token"
_TIMEOUT = 20.0
# a file is written to a disk that may be busy, and lyrics may be searched
_LONG_TIMEOUT = 300.0
_END_ATTEMPTS = 4
_PIECE = 1024 * 1024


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
            await self._call("POST", f"/jobs/{job_id}", json=body)
        except CoreError as error:
            if error.status in (404, 409):
                raise JobOverError(job_id) from None
            raise

    async def lyrics(self, path: str) -> list[dict[str, Any]] | None:
        """The lines that are sung in a track; ``None`` without lyrics."""
        try:
            answer = await self._call(
                "GET", "/lyrics", params={"path": path}, timeout=_LONG_TIMEOUT
            )
        except CoreError as error:
            if error.status == 404:
                return None
            raise
        return answer.json()["lines"]

    async def store_words(
        self, path: str, duration_ms: int, lines: list[dict[str, Any]]
    ) -> None:
        body = {"path": path, "duration_ms": duration_ms, "lines": lines}
        await self._call("PUT", "/lyrics/words", json=body, timeout=_LONG_TIMEOUT)

    async def fetch(self, path: str, target: Path) -> None:
        """Copy the file of a track to ``target``."""
        try:
            async with self._http.stream(
                "GET",
                f"{self._url}/files",
                params={"path": path},
                headers=self._headers,
                timeout=_LONG_TIMEOUT,
            ) as answer:
                _check("/files", answer)
                with target.open("wb") as out:
                    async for piece in answer.aiter_bytes(_PIECE):
                        await asyncio.to_thread(out.write, piece)
        except httpx.HTTPError as error:
            raise CoreError(f"/files: {error or type(error).__name__}") from None

    async def store_instrumental(self, path: str, file: Path) -> None:
        async def pieces() -> AsyncIterator[bytes]:
            with file.open("rb") as source:
                while piece := await asyncio.to_thread(source.read, _PIECE):
                    yield piece

        await self._call(
            "PUT",
            "/files/instrumental",
            params={"path": path},
            content=pieces(),
            timeout=_LONG_TIMEOUT,
        )

    async def _call(
        self, method: str, path: str, *, timeout: float = _TIMEOUT, **options: Any
    ) -> httpx.Response:
        try:
            response = await self._http.request(
                method,
                f"{self._url}{path}",
                headers=self._headers,
                timeout=timeout,
                **options,
            )
        except httpx.HTTPError as error:
            raise CoreError(f"{path}: {error or type(error).__name__}") from None
        _check(path, response)
        return response


def _check(path: str, response: httpx.Response) -> None:
    if response.status_code >= 300:
        raise CoreError(f"{path} answered {response.status_code}", response.status_code)
