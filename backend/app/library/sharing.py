"""What a shared link leads to: an album of the library or a finished request.

A link carries a payload the bot gets with ``/start``: ``al_<album id>`` or
``req_<request id>``. Only people with access are answered (the bot asks for
nobody else), and they learn names and the format, not whose request it was.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import ExternalServiceError, OwnifyError
from app.core.navidrome_client import is_not_found
from app.db import repository
from app.db.models import Request
from app.db.statuses import COMPLETED_STATES
from app.library.service import LibraryService

ALBUM, REQUEST = "al_", "req_"
# the answer of the library for an id it does not have
_REQUEST_ID = re.compile(r"[0-9a-f]{32}")
_SHARED_TYPES = ("album", "track")


@dataclass(frozen=True)
class Shared:
    """A release somebody shared."""

    artist_name: str | None
    album_name: str | None
    # the song, when a single track was requested
    track_title: str | None = None
    # its format; nothing of files that are gone
    quality: str | None = None
    # its album in the library; None when the files are gone
    album_id: str | None = None
    # the request of the link, whose input can be asked for once more
    request: Request | None = None


class Sharing:
    """Finds what a payload names."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        library: LibraryService,
    ) -> None:
        self._session_factory = session_factory
        self._library = library

    async def find(self, payload: str) -> Shared | None:
        """The release of ``payload``; ``None`` when it leads nowhere.

        Raises:
            ExternalServiceError: The library does not answer.
        """
        if payload.startswith(ALBUM):
            return await self._album(payload.removeprefix(ALBUM))
        request_id = payload.removeprefix(REQUEST)
        if payload.startswith(REQUEST) and _REQUEST_ID.fullmatch(request_id):
            return await self._request(request_id)
        return None

    async def _album(self, album_id: str) -> Shared | None:
        try:
            album = await self._library.get_album(album_id)
        except ExternalServiceError as error:
            if is_not_found(error):
                return None
            raise
        except OwnifyError:  # not an id
            return None
        return Shared(
            album["artist"], album["name"], quality=album["format"], album_id=album_id
        )

    async def _request(self, request_id: str) -> Shared | None:
        async with self._session_factory() as session:
            row = await repository.get_request(session, request_id)
        if (
            row is None
            or row.status not in COMPLETED_STATES
            or row.request_type not in _SHARED_TYPES
        ):
            return None
        entry = None
        if row.deleted_at is None:
            entry = await self._library.find_album(row.artist_name, row.album_name)
        return Shared(
            row.artist_name,
            row.album_name,
            track_title=row.track_title if row.request_type == "track" else None,
            quality=row.audio_quality if entry else None,
            album_id=entry.id if entry else None,
            request=row,
        )
