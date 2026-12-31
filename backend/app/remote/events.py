"""Telling the containers what happened in the library.

Events are hints, sent beside the work they are about: a container that does
not answer costs an import nothing and gets the event at most three times.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.task_manager import TaskManager
from app.db import repository
from app.remote.client import RemoteClient, RemoteError
from app.remote.directory import RemoteDirectory
from app.remote.protocol import (
    LYRICS_WRITTEN,
    TRACK_IMPORTED,
    Event,
    EventData,
    EventType,
)
from app.remote.targets import ordered, track_of_row

logger = logging.getLogger(__name__)

# seconds to wait before each attempt
ATTEMPTS = (0.0, 30.0, 300.0)


class EventSender:
    """Sends an event to every container that asked for its type."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        directory: RemoteDirectory,
        client: RemoteClient,
        task_manager: TaskManager,
        music_dir: str,
    ) -> None:
        self._session_factory = session_factory
        self._directory = directory
        self._client = client
        self._tasks = task_manager
        self._music_dir = Path(music_dir)

    async def imported(self, request_id: str) -> None:
        """The files of a request are in the library."""
        await self._announce(TRACK_IMPORTED, request_id)

    async def lyrics_written(self, request_id: str) -> None:
        """A lyrics run of a request has ended."""
        await self._announce(LYRICS_WRITTEN, request_id)

    async def _announce(self, kind: EventType, request_id: str) -> None:
        """Start the delivery and return at once."""
        names = [
            manifest.name
            for manifest in self._directory.available()
            if kind in manifest.events
        ]
        if names:
            event_id = uuid.uuid4().hex
            await self._tasks.spawn(
                f"remote:event:{event_id}",
                self._deliver(event_id, kind, request_id, names),
                supervisor=True,
            )

    async def _deliver(
        self, event_id: str, kind: EventType, request_id: str, names: list[str]
    ) -> None:
        data = await self._data(kind, request_id)
        if data is None:
            return
        event = Event(
            id=event_id,
            type=kind,
            created_at=datetime.now(UTC).isoformat(),
            data=data,
        )
        await asyncio.gather(*(self._send(name, event) for name in names))

    async def _data(self, kind: EventType, request_id: str) -> EventData | None:
        async with self._session_factory() as session:
            row = await repository.get_request_with_tracks(session, request_id)
            if row is None:
                return None
            tracks = []
            for track in ordered(row.tracks):
                item = track_of_row(track, self._music_dir)
                if kind == LYRICS_WRITTEN:
                    item.language = track.source_language
                    item.lyrics = track.lyrics_status
                tracks.append(item)
            return EventData(
                request_id=request_id,
                artist=row.artist_name,
                album=row.album_name,
                tracks=tracks,
            )

    async def _send(self, name: str, event: Event) -> None:
        address = self._directory.address(name)
        if address is None:
            return
        trouble = ""
        for pause in ATTEMPTS:
            await asyncio.sleep(pause)
            try:
                await self._client.send(address, event)
                return
            except RemoteError as error:
                trouble = str(error)
        logger.warning("extension %r missed %s: %s", name, event.type, trouble)
