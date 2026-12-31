"""The page of one track: what Navidrome and the database know about it.

Nothing is measured here. The values come from the track row of the
album's requests; a track no request knows has only Navidrome's format.
Everybody allowed to use the library may read them, whoever requested the
album; the id of the request is given to its owner only.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.audio.replaygain import read_track_range
from app.db import repository
from app.db.lyrics_statuses import LYRICS_PENDING
from app.db.models import Track
from app.library.album_details import track_format
from app.library.service import LibraryService, SongFacts
from app.lyrics.lyrics_reader import read_lyrics
from app.pipeline.audio_format import AudioFormat

logger = logging.getLogger(__name__)

ANALYZED = "analyzed"
PENDING = "pending"
UNKNOWN = "unknown"


class FoundTrack(NamedTuple):
    """A song of the library with its album and its track row."""

    facts: SongFacts
    album: dict[str, Any] | None
    row: Track | None


class TrackPageService:
    """Finds a track by its Navidrome id and describes it."""

    def __init__(
        self,
        library: LibraryService,
        session_factory: async_sessionmaker[AsyncSession],
        music_dir: Path,
        read_range: Callable[[str], float | None] = read_track_range,
    ) -> None:
        self._library = library
        self._session_factory = session_factory
        self._music_dir = music_dir
        self._read_range = read_range

    async def find(
        self, song_id: str, telegram_user_id: int | None = None
    ) -> FoundTrack:
        """The song, its album and its row.

        Raises:
            ExternalServiceError: Navidrome does not answer or has no such song.
        """
        facts = await self._library.get_song_facts(song_id)
        album_id = facts.song["album_id"]
        if not album_id:
            return FoundTrack(facts, None, None)
        album = await self._library.get_album(album_id, telegram_user_id)
        rows = await self._library.album_track_rows(album)
        return FoundTrack(facts, album, rows.get(song_id))

    async def describe(self, found: FoundTrack) -> dict[str, Any]:
        """The facts of the track's page."""
        facts, album, row = found
        song = facts.song
        return {
            **{key: song[key] for key in _SONG_FIELDS},
            "cover_art_id": facts.cover_art_id,
            "format": (track_format(row) if row else None) or song["format"],
            "lossy": _lossy(row, facts.audio),
            "sound": await self._sound(
                row, facts.audio, album["gapless"] if album else None
            ),
            "lyrics_status": row.lyrics_status if row else None,
            "request_id": album["request_id"] if album else None,
        }

    async def lyrics(self, song_id: str) -> dict[str, Any]:
        """The whole lyrics; no lyrics is an answer with no lines."""
        row = (await self.find(song_id)).row
        found = (
            await asyncio.to_thread(read_lyrics, row.lyrics_file_path, self._music_dir)
            if row
            else None
        )
        return {
            "status": row.lyrics_status if row else None,
            "kind": found.kind if found else None,
            "source_language": row.source_language if row else None,
            "lines": [line._asdict() for line in found.lines] if found else [],
            "version": found.version if found else None,
            "bilingual": found.bilingual if found else False,
            "editable": bool(
                found and row and found.editable and row.lyrics_status != LYRICS_PENDING
            ),
            "edited": bool(found and row and row.lyrics_edited_at),
        }

    async def _sound(
        self, row: Track | None, audio: AudioFormat | None, gapless: bool | None
    ) -> dict[str, Any]:
        known = {
            "state": UNKNOWN,
            "codec": (row.codec if row else None) or (audio.codec if audio else None),
            **{
                key: (getattr(row, key) if row else None) or getattr(audio, key, None)
                for key in ("bit_depth", "sample_rate", "bitrate_kbps")
            },
            "gapless": gapless,
        }
        if row is None:
            return known
        if not row.audio_analyzed_at:
            return {**known, "state": PENDING}
        return {
            **known,
            "state": ANALYZED,
            "loudness_lufs": row.loudness_lufs,
            "loudness_range_lu": await self._range(row),
            "track_gain": row.rg_track_gain,
            "album_gain": row.rg_album_gain,
            "track_peak": row.rg_track_peak,
            "album_peak": row.rg_album_peak,
            "enc_delay": row.enc_delay,
            "enc_padding": row.enc_padding,
            "leading_silence_ms": row.leading_silence_ms,
            "trailing_silence_ms": row.trailing_silence_ms,
        }

    async def _range(self, row: Track) -> float | None:
        """The stored range, or the one an earlier analysis left in the file."""
        if row.loudness_range_lu is not None or not row.file_path:
            return row.loudness_range_lu
        found = await asyncio.to_thread(self._read_range, row.file_path)
        if found is not None:
            try:
                async with self._session_factory() as session:
                    await repository.set_track_loudness_range(session, row.id, found)
            except Exception:  # noqa: BLE001 - the page has its value already
                logger.exception("track %s: the range was not stored", row.id)
        return found


_SONG_FIELDS = (
    "id",
    "title",
    "artist",
    "artist_id",
    "album",
    "album_id",
    "track_number",
    "disc_number",
    "duration_ms",
)


def _lossy(row: Track | None, audio: AudioFormat | None) -> bool:
    if row is not None and row.codec:
        return bool(row.lossy)
    return audio is not None and not audio.lossless
