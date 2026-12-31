"""File importer: files from a folder into the library.

Moves/hardlinks files from a working folder into ``/data/music`` with
``{artist}/{album}/{track_number:02d} - {title}`` naming; tracks of a multi-disc release carry a
``{disc}-`` prefix so equal track numbers on different discs never share a
destination. Hardlinks are attempted first (source and
destination live on the same ``./data`` mount); ``shutil.move`` covers
cross-filesystem edge cases (a full copy, so every filesystem step —
directory creation, link/move, album listing — runs on a worker thread via
``asyncio.to_thread``). Audio tags are parsed with ``tinytag`` the same way
so the returned ``ImportedTrack`` objects carry real
``title`` / ``track_number`` / ``disc_number`` / ``duration`` values instead
of placeholders. Each file's :class:`AudioFormat` (codec, bit depth,
sample rate, bitrate) is read with ``mutagen`` before it is linked.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from tinytag import TinyTag

from app.config import Settings
from app.core.journal import record
from app.pipeline.audio_format import AudioFormat, read_audio_format
from app.pipeline.track_tags import TrackTags, fill_missing_tags

logger = logging.getLogger(__name__)

# Characters unsafe in path components on common filesystems.
_UNSAFE_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_DEFAULT_COMPONENT = "Unknown"
_AUDIO_SUFFIXES = frozenset({".flac", ".mp3", ".m4a", ".ogg", ".opus"})


@dataclass
class ImportedTrack:
    """A track successfully imported into the music library."""

    file_path: str
    title: str
    track_number: int
    duration: int
    disc_number: int | None = None
    format: AudioFormat | None = None
    isrc: str | None = None
    # the track's own artist, where the album has several
    artist_name: str | None = None


@dataclass(frozen=True)
class TrackHint:
    """What the source knows about one file, used where its tags are silent.

    The streaming sources deliver untagged files named after their position
    (``1-01.flac``); the job tells the real title and numbers.
    """

    title: str | None = None
    track_number: int | None = None
    disc_number: int | None = None


@dataclass(frozen=True)
class _ParsedMetadata:
    """Audio tags read from an imported file."""

    title: str | None = None
    track_number: int | None = None
    duration: float | None = None
    disc_number: int | None = None
    disc_total: int | None = None
    format: AudioFormat | None = None


def safe_component(value: str) -> str:
    """Sanitize a path component for filesystem safety."""
    cleaned = _UNSAFE_CHARS.sub("_", value.strip())
    return cleaned.strip(" .") or _DEFAULT_COMPONENT


def album_folder(music_dir: Path, artist: str, album: str) -> Path:
    """The folder the importer writes an album to: ``{music}/{artist}/{album}``."""
    return music_dir / safe_component(artist) / safe_component(album)


def track_filename(
    title: str, track_number: int, suffix: str, *, disc_number: int | None = None
) -> str:
    """The name of a track's file (``{disc}-`` prefix for multi-disc)."""
    disc_prefix = f"{disc_number}-" if disc_number is not None else ""
    return f"{disc_prefix}{track_number:02d} - {safe_component(title)}{suffix}"


def _tag_number(raw: object) -> int | None:
    """Parse a numeric tag such as ``3`` or ``"3/12"``; ``None`` when absent."""
    if raw is None:
        return None
    try:
        return int(str(raw).split("/")[0].strip())
    except (ValueError, TypeError):
        return None


def _read_tags_sync(file_path: str) -> _ParsedMetadata:
    """Read audio tags with tinytag; runs on a worker thread."""
    audio_format = read_audio_format(file_path)
    try:
        tag = TinyTag.get(file_path)
    except Exception as error:  # corrupt, unreadable, or unsupported files
        logger.warning("Could not read tags from %s: %s", file_path, error)
        return _ParsedMetadata(format=audio_format)

    raw_track = getattr(tag, "track", None) or getattr(tag, "track_number", None)
    return _ParsedMetadata(
        title=tag.title,
        track_number=_tag_number(raw_track),
        duration=float(tag.duration) if tag.duration else None,
        disc_number=_tag_number(getattr(tag, "disc", None)),
        disc_total=_tag_number(getattr(tag, "disc_total", None)),
        format=audio_format,
    )


def _with_hint(tags: _ParsedMetadata, hint: TrackHint | None) -> _ParsedMetadata:
    """``tags`` with the hint's values where the tags are silent."""
    if hint is None:
        return tags
    return _ParsedMetadata(
        title=tags.title or hint.title,
        track_number=tags.track_number or hint.track_number,
        duration=tags.duration,
        disc_number=tags.disc_number or hint.disc_number,
        disc_total=tags.disc_total,
        format=tags.format,
    )


def _looks_complete(tracks: list[ImportedTrack]) -> bool:
    """At least two tracks, numbered ``1..N`` without gaps on every disc."""
    if len(tracks) < 2:
        return False
    numbers_by_disc: dict[int, list[int]] = {}
    for track in tracks:
        numbers_by_disc.setdefault(track.disc_number or 1, []).append(
            track.track_number
        )
    return all(
        sorted(numbers) == list(range(1, len(numbers) + 1))
        for numbers in numbers_by_disc.values()
    )


_DISC_FOLDER = re.compile(r"^(?:cd|disc|disk)\s*[-_.]?\s*(\d{1,2})$", re.IGNORECASE)


def _with_folder_disc(tags: _ParsedMetadata, path: str) -> _ParsedMetadata:
    """Take the disc number from a ``CD 2`` / ``Disc 2`` folder when untagged."""
    if tags.disc_number:
        return tags
    match = _DISC_FOLDER.match(Path(path).parent.name.strip())
    if match is None:
        return tags
    return dataclasses.replace(tags, disc_number=int(match.group(1)))


def _is_multi_disc(metadata: list[_ParsedMetadata]) -> bool:
    """A release is multi-disc when any file sits on, or announces, disc 2+."""
    return any(
        (item.disc_number or 0) > 1 or (item.disc_total or 0) > 1 for item in metadata
    )


class FileImporter:
    """Import audio files into ``{MUSIC_DIR}/{artist}/{album}/``.

    Reads tags from every source file (via ``tinytag`` offloaded to a worker
    thread), builds destinations (``{track_number:02d} -
    {title}{ext}``, prefixed with ``{disc}-`` for multi-disc releases), and
    links each file into the library. Existing destinations are never
    overwritten (idempotent).
    """

    def __init__(self, settings: Settings) -> None:
        """Bind the importer to the configured music library directory."""
        self._music_dir = Path(settings.music_dir)

    async def import_files(
        self,
        source_paths: list[str],
        artist: str,
        album: str,
        request_id: str,
        hints: list[TrackHint] | None = None,
    ) -> list[ImportedTrack]:
        """Import a set of audio files; return parsed ``ImportedTrack`` objects.

        ``hints`` (one per file, same order) fill in what a file's tags do not
        say; missing tags are then written into the imported file.
        """
        destination_dir = await asyncio.to_thread(
            self._prepare_destination, artist, album
        )
        logger.info(
            "Importing %d file(s) for request %s into %s",
            len(source_paths),
            request_id,
            destination_dir,
        )
        metadata = [
            _with_hint(_with_folder_disc(await self._read_metadata(path), path), hint)
            for path, hint in zip(
                source_paths, hints or [None] * len(source_paths), strict=True
            )
        ]
        multi_disc = _is_multi_disc(metadata)
        tracks: list[ImportedTrack] = []
        for index, (source_path, tags) in enumerate(
            zip(source_paths, metadata, strict=True), start=1
        ):
            source = Path(source_path)
            title = tags.title or source.stem
            track_number = tags.track_number or index
            disc_number = (tags.disc_number or 1) if multi_disc else tags.disc_number
            destination = destination_dir / track_filename(
                title,
                track_number,
                source.suffix,
                disc_number=disc_number if multi_disc else None,
            )
            await asyncio.to_thread(self._link_or_move, str(source), str(destination))
            await self._fill_tags(
                destination,
                TrackTags(title, artist, artist, album, track_number, disc_number),
            )
            tracks.append(
                ImportedTrack(
                    file_path=str(destination),
                    title=title,
                    track_number=track_number,
                    duration=int(tags.duration or 0),
                    disc_number=disc_number,
                    format=tags.format,
                )
            )
        return tracks

    async def import_single_track(
        self,
        source_path: str,
        artist: str,
        album: str,
        track_title: str,
        track_number: int | None,
        disc_number: int | None = None,
    ) -> ImportedTrack:
        """Import a single track with the provided title and position.

        The file is named after the catalog's title and place on its album
        (``track_number`` / ``disc_number``), falling back to the file's own
        tags and, last, to track ``1``; a disc above 1 prefixes the name like
        an album import of a multi-disc release does. The returned track
        reports the file's tags where it has them.
        """
        source = Path(source_path)
        metadata = await self._read_metadata(str(source))
        number = track_number or metadata.track_number or 1
        disc = disc_number or metadata.disc_number
        destination_dir = await asyncio.to_thread(
            self._prepare_destination, artist, album
        )
        name = track_title or metadata.title or source.stem
        destination = destination_dir / track_filename(
            name,
            number,
            source.suffix,
            disc_number=disc if disc and disc > 1 else None,
        )
        await asyncio.to_thread(self._link_or_move, str(source), str(destination))
        await self._fill_tags(
            destination, TrackTags(name, artist, artist, album, number, disc)
        )
        return ImportedTrack(
            file_path=str(destination),
            title=metadata.title or name,
            track_number=metadata.track_number or number,
            duration=int(metadata.duration or 0),
            disc_number=metadata.disc_number or disc,
            format=metadata.format,
        )

    async def scan_complete_album(self, artist: str, album: str) -> list[ImportedTrack]:
        """Return the album's tracks when it already sits complete in the library.

        Looks in the exact directory :meth:`import_files` writes to
        (``{MUSIC_DIR}/{artist}/{album}`` with the same sanitization) and reads
        the tags of every audio file there. The result counts as a complete
        album only when it holds at least two tracks whose numbers run
        ``1..N`` without gaps on every disc — a lone file left by an earlier
        single-track request (e.g. ``05 - Song.flac``) is not an album.

        Returns:
            The tracks as :class:`ImportedTrack` objects (paths, tag titles,
            numbers, durations, discs), or ``[]`` when the directory is
            missing, unreadable, or does not look like a complete album.
        """
        album_dir = album_folder(self._music_dir, artist, album)
        try:
            files = await asyncio.to_thread(_list_audio_files, album_dir)
        except OSError:
            return []
        tracks: list[ImportedTrack] = []
        for index, path in enumerate(files, start=1):
            tags = await self._read_metadata(str(path))
            tracks.append(
                ImportedTrack(
                    file_path=str(path),
                    title=tags.title or path.stem,
                    track_number=tags.track_number or index,
                    duration=int(tags.duration or 0),
                    disc_number=tags.disc_number,
                    format=tags.format,
                )
            )
        return tracks if _looks_complete(tracks) else []

    # ─── Internal helpers ─────────────────────────────────────────────────────

    def _prepare_destination(self, artist: str, album: str) -> Path:
        """Create and return ``{MUSIC_DIR}/{artist}/{album}`` (sanitized)."""
        destination_dir = album_folder(self._music_dir, artist, album)
        destination_dir.mkdir(parents=True, exist_ok=True)
        return destination_dir

    @staticmethod
    async def _fill_tags(destination: Path, tags: TrackTags) -> None:
        """Write the tags the imported file lacks (worker thread)."""
        await asyncio.to_thread(fill_missing_tags, str(destination), tags)

    async def _read_metadata(self, file_path: str) -> _ParsedMetadata:
        """Read audio tags on a worker thread to keep the event loop free."""
        return await asyncio.to_thread(_read_tags_sync, file_path)

    @staticmethod
    def _link_or_move(source: str, destination: str) -> None:
        """Hardlink ``source`` to ``destination``; fall back to a move."""
        if os.path.exists(destination):
            logger.info("Destination already exists, skipping: %s", destination)
            return
        try:
            os.link(source, destination)
            logger.info("Hardlinked %s -> %s", source, destination)
        except OSError:
            logger.info("Hardlink failed for %s, falling back to move", source)
            shutil.move(source, destination)
        record("file_written", what="audio", path=destination)


def _list_audio_files(directory: Path) -> list[Path]:
    """Sorted audio files directly inside ``directory`` (raises ``OSError``)."""
    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in _AUDIO_SUFFIXES
    )
