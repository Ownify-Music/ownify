"""What an action is done to: the facts of a track, an album or a request.

A container gets names and numbers, and the paths of the files only when the
action asks for them; paths are relative to the music folder.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import ExternalServiceError
from app.core.problems import Problem
from app.core.tg_notifier import card_track_title
from app.db import repository
from app.db.models import Track
from app.library.service import LibraryService
from app.remote.errors import ActionError
from app.remote.protocol import Target, TargetKind, TargetTrack

_NOT_FOUND_CODES = frozenset({70})


def path_in(music_dir: Path, file_path: str | None) -> str | None:
    """The path below the music folder; ``None`` for a file elsewhere."""
    if not file_path:
        return None
    try:
        return Path(file_path).relative_to(music_dir).as_posix()
    except ValueError:
        return None


def track_of_row(track: Track, music_dir: Path | None) -> TargetTrack:
    """A track row for a container, with its path when a folder is given."""
    return TargetTrack(
        title=track.title,
        artist=track.artist_name,
        disc_number=track.disc_number,
        track_number=track.track_number,
        isrc=track.isrc,
        path=path_in(music_dir, track.file_path) if music_dir else None,
    )


def ordered(tracks: Sequence[Track]) -> list[Track]:
    """Track rows in the order of the album."""
    return sorted(tracks, key=lambda t: (t.disc_number or 1, t.track_number or 0, t.id))


def requested_track(request: Target) -> Target:
    """The track a request was made for; an album request has none."""
    if request.title is None:
        raise ActionError(Problem.INVALID_REQUEST, "the request is not for one track")
    title = request.title.casefold()
    named = [track for track in request.tracks if track.title.casefold() == title]
    tracks = (named or request.tracks)[:1]
    return request.model_copy(
        update={
            "kind": "track",
            "isrc": tracks[0].isrc if tracks else None,
            "tracks": tracks,
        }
    )


class TargetResolver:
    """Reads the facts of a target the user may act on."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        library: LibraryService,
        music_dir: str,
    ) -> None:
        self._session_factory = session_factory
        self._library = library
        self._music_dir = Path(music_dir)

    async def resolve(
        self, kind: TargetKind, target_id: str, telegram_user_id: int, *, files: bool
    ) -> Target:
        """The target; :class:`ActionError` when the user has no such thing."""
        if kind == "request":
            return await self._request(target_id, telegram_user_id, files)
        try:
            if kind == "album":
                return await self._album(target_id, files)
            return await self._track(target_id, files)
        except ExternalServiceError as error:
            details = error.details if isinstance(error.details, dict) else {}
            if details.get("subsonic_code") in _NOT_FOUND_CODES:
                raise ActionError(
                    Problem.LIBRARY_ITEM_NOT_FOUND, f"no {kind} {target_id!r}"
                ) from None
            raise ActionError(Problem.NAVIDROME_UNAVAILABLE, error.message) from None

    async def _request(
        self, request_id: str, telegram_user_id: int, files: bool
    ) -> Target:
        async with self._session_factory() as session:
            row = await repository.get_request_with_tracks(session, request_id)
            if row is None or row.telegram_user_id != telegram_user_id:
                raise ActionError(Problem.REQUEST_NOT_FOUND, "Request not found")
            folder = self._music_dir if files else None
            return Target(
                kind="request",
                id=request_id,
                artist=row.artist_name,
                title=card_track_title(row),
                album=row.album_name,
                tracks=[track_of_row(track, folder) for track in ordered(row.tracks)],
            )

    async def _album(self, album_id: str, files: bool) -> Target:
        album = await self._library.get_album(album_id)
        rows = await self._library.album_track_rows(album)
        return Target(
            kind="album",
            id=album_id,
            artist=album["artist"],
            album=album["name"],
            year=album["year"],
            tracks=[
                self._song(song, rows.get(song["id"]), album["artist"], files)
                for song in album["songs"]
            ],
        )

    async def _track(self, song_id: str, files: bool) -> Target:
        song = await self._library.get_song(song_id)
        row = None
        if song.get("album_id"):
            album = await self._library.get_album(song["album_id"])
            row = (await self._library.album_track_rows(album)).get(song_id)
        track = self._song(song, row, song.get("artist"), files)
        return Target(
            kind="track",
            id=song_id,
            artist=song.get("artist"),
            title=song["title"],
            album=song.get("album"),
            isrc=track.isrc,
            tracks=[track],
        )

    def _song(
        self,
        song: Mapping[str, Any],
        row: Track | None,
        artist: str | None,
        files: bool,
    ) -> TargetTrack:
        return TargetTrack(
            title=song["title"],
            artist=song.get("artist") or (row.artist_name if row else None) or artist,
            disc_number=song["disc_number"],
            track_number=song["track_number"],
            isrc=row.isrc if row else None,
            path=path_in(self._music_dir, row.file_path) if row and files else None,
        )
