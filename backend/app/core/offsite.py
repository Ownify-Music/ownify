"""Copies of the archives outside the house, through rclone.

The container ``rclone`` has the keys of the storage and does the copying; it
sees the archives read-only. This side tells it over its remote control API
what to copy and what to delete, and deletes nothing but archives of its own.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import httpx

from app.config import Settings
from app.core.backup import is_archive_name

logger = logging.getLogger(__name__)

# where the container sees the archives
ARCHIVES = "/archives"
POLL_SECONDS = 5.0
COPY_SECONDS = 6 * 3600.0
_CALL_SECONDS = 60.0


class OffsiteError(Exception):
    """The storage or rclone refused; the text is for the log."""


class OffsiteUnreachableError(OffsiteError):
    """rclone itself does not answer."""


class OffsiteCopies:
    """Keeps the newest archives on a remote."""

    def __init__(
        self,
        settings: Settings,
        http_client: httpx.AsyncClient,
        sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
    ) -> None:
        self._remote = settings.offsite_remote.strip()
        self._url = settings.offsite_url.rstrip("/")
        self._auth = ("ownify", settings.offsite_password)
        self._keep = settings.offsite_retention_count
        self._http_client = http_client
        self._sleep = sleep

    @property
    def enabled(self) -> bool:
        return bool(self._remote)

    async def sync(self, archives: Sequence[Path]) -> list[str]:
        """Copy what is missing there, then delete what is too old.

        Args:
            archives: Those that are here, the newest first.

        Returns:
            The names that were copied.

        Raises:
            OffsiteError: something did not work; nothing was deleted then.
        """
        there = await self._list()
        wanted = archives[: self._keep] if self._keep > 0 else archives
        busy = await self._in_transfer()
        copied = []
        # the newest first: it matters most
        for archive in wanted:
            size = archive.stat().st_size
            # some storages do not tell the size (-1)
            if there.get(archive.name) in (size, -1) or archive.name in busy:
                continue
            await self._copy(archive.name)
            logger.info("offsite: %s is copied", archive.name)
            copied.append(archive.name)
        await self._prune({*there, *copied})
        return copied

    async def _list(self) -> dict[str, int]:
        """Our archives on the remote with their sizes."""
        await self._call("operations/mkdir", fs=self._remote, remote="")
        answer = await self._call(
            "operations/list", fs=self._remote, remote="", opt={"filesOnly": True}
        )
        return {
            item["Name"]: int(item.get("Size", -1))
            for item in answer.get("list") or []
            if is_archive_name(str(item.get("Name")))
        }

    async def _in_transfer(self) -> set[str]:
        """What rclone copies already, since before a restart of ours."""
        answer = await self._call("core/stats")
        return {str(item.get("name")) for item in answer.get("transferring") or []}

    async def _copy(self, name: str) -> None:
        started = await self._call(
            "operations/copyfile",
            srcFs=ARCHIVES,
            srcRemote=name,
            dstFs=self._remote,
            dstRemote=name,
            _async=True,
        )
        waited = 0.0
        while waited < COPY_SECONDS:
            job = await self._call("job/status", jobid=started.get("jobid"))
            if job.get("finished"):
                if job.get("success"):
                    return
                raise OffsiteError(f"{name}: {job.get('error')}")
            await self._sleep(POLL_SECONDS)
            waited += POLL_SECONDS
        raise OffsiteError(f"{name}: still not copied")

    async def _prune(self, names: set[str]) -> None:
        if self._keep <= 0:
            return
        for name in sorted(names, reverse=True)[self._keep :]:
            await self._call("operations/deletefile", fs=self._remote, remote=name)
            logger.info("offsite: %s is deleted, it is too old", name)

    async def _call(self, method: str, **params: Any) -> Mapping[str, Any]:
        try:
            answer = await self._http_client.post(
                f"{self._url}/{method}",
                json=params,
                auth=self._auth,
                timeout=_CALL_SECONDS,
            )
        except httpx.HTTPError as error:
            raise OffsiteUnreachableError(f"rclone does not answer: {error}") from error
        try:
            body = answer.json()
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        if answer.status_code != httpx.codes.OK:
            reason = body.get("error") or f"HTTP {answer.status_code}"
            raise OffsiteError(f"{method}: {reason}")
        return body
