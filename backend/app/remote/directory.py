"""Which containers there are, what they can do and whether they answer.

A name of ``ENABLED_EXTENSIONS`` with ``EXTENSION_<NAME>_URL`` is a
container. Its manifest is read in the background, so the backend starts
without waiting for anybody, and read again every few minutes.
"""

from __future__ import annotations

import asyncio
import hmac
import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from app.extensions.folders import enabled_names, token_variable, url_variable
from app.remote.client import (
    RemoteAddress,
    RemoteClient,
    RemoteError,
    RemoteInvalidError,
)
from app.remote.protocol import Manifest

logger = logging.getLogger(__name__)

TASK = "remote:manifests"
REFRESH_SECONDS = 300.0
# while one of them does not answer
RETRY_SECONDS = 30.0
# so many failures in a row and its buttons disappear
FAILURES_TO_BE_DOWN = 2


def configured_addresses(
    environ: Mapping[str, str] | None = None,
) -> list[RemoteAddress]:
    """The enabled containers with an address; without a token they stay unused."""
    env = os.environ if environ is None else environ
    found: list[RemoteAddress] = []
    for name in sorted(enabled_names(env)):
        url = env.get(url_variable(name), "").strip().rstrip("/")
        if not url:
            continue
        token = env.get(token_variable(name), "").strip()
        if not token:
            logger.warning(
                "extension %r is not used: %s is empty", name, token_variable(name)
            )
            continue
        found.append(RemoteAddress(name, url, token))
    return found


@dataclass
class _Entry:
    address: RemoteAddress
    manifest: Manifest | None = None
    failures: int = 0
    # the last reported trouble, so that it is logged once
    trouble: str = ""
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class RemoteDirectory:
    """The containers and the last thing each of them said about itself."""

    def __init__(self, client: RemoteClient, addresses: list[RemoteAddress]) -> None:
        self._client = client
        self._entries = {item.name: _Entry(item) for item in addresses}
        self._wake = asyncio.Event()

    @property
    def names(self) -> list[str]:
        """Every container in use, answering or not."""
        return list(self._entries)

    def address(self, name: str) -> RemoteAddress | None:
        """Where the container ``name`` is."""
        entry = self._entries.get(name)
        return entry.address if entry else None

    def manifest(self, name: str) -> Manifest | None:
        """The manifest of a container that can be used now."""
        entry = self._entries.get(name)
        if entry is None or entry.failures >= FAILURES_TO_BE_DOWN:
            return None
        return entry.manifest

    def known(self, name: str) -> Manifest | None:
        """The last valid manifest, also of a container that missed a look.

        For what the container asks of the core: a call proves it is there.
        """
        entry = self._entries.get(name)
        return entry.manifest if entry else None

    def available(self) -> list[Manifest]:
        """The manifests of the containers that can be used now, by name."""
        found = (self.manifest(name) for name in self._entries)
        return [manifest for manifest in found if manifest is not None]

    def name_of_token(self, token: str | None) -> str | None:
        """Whose token this is."""
        shown = (token or "").encode()
        owner = None
        for name, entry in self._entries.items():
            if hmac.compare_digest(shown, entry.address.token.encode()):
                owner = name
        return owner

    def reachability(self) -> dict[str, bool]:
        """``{name: can be used}`` for the health endpoint."""
        return {name: self.manifest(name) is not None for name in self._entries}

    async def refresh(self, name: str) -> bool:
        """Read one manifest now; trouble is remembered, never raised.

        Whether the container can be used.
        """
        entry = self._entries[name]
        async with entry.lock:
            try:
                manifest = await self._client.manifest(entry.address)
            except RemoteInvalidError as error:
                # it answers, but with something this core cannot use
                entry.manifest = None
                self._note(entry, f"manifest refused: {error}")
            except RemoteError as error:
                self._note(entry, f"does not answer: {error}")
            else:
                if entry.trouble or entry.manifest is None:
                    logger.info("extension %r %s is ready", name, manifest.version)
                entry.manifest, entry.failures, entry.trouble = manifest, 0, ""
            return entry.failures == 0

    def _note(self, entry: _Entry, trouble: str) -> None:
        entry.failures += 1
        if trouble != entry.trouble:
            logger.warning("extension %r %s", entry.address.name, trouble)
            entry.trouble = trouble

    def report_failure(self, name: str) -> None:
        """A call to the container failed: look at it again without waiting."""
        entry = self._entries.get(name)
        if entry is not None:
            entry.failures += 1
            self._wake.set()

    async def refresh_all(self) -> None:
        """Read every manifest, side by side."""
        await asyncio.gather(*(self.refresh(name) for name in self._entries))

    async def run(self) -> None:
        """Keep the manifests fresh for as long as the backend lives."""
        while True:
            self._wake.clear()
            await self.refresh_all()
            troubled = any(entry.failures for entry in self._entries.values())
            wait = RETRY_SECONDS if troubled else REFRESH_SECONDS
            try:
                await asyncio.wait_for(self._wake.wait(), wait)
            except TimeoutError:
                continue
