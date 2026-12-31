"""Let a better file take the place of a track of the library.

The new file gets the old one's identity tags, its name and its rows, so
for the player it stays the same song: play counts, stars and playlists
keep it, and the lyrics beside it still belong to it. Every step leaves a
library that plays: the old file goes last, and a stop before that is
finished by :func:`remove_replaced_files` at the next start.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import mutagen
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.audio.cover_embedder import embedded_picture, write_picture
from app.db import repository
from app.pipeline.audio_format import AudioFormat, format_fields, read_audio_format
from app.pipeline.file_tags_writer import (
    hidden_copy_of,
    sync_to_disk,
    take_mode_and_owner,
    writable,
)
from app.pipeline.identity_tags import (
    WRITABLE_SUFFIXES,
    read_identity,
    write_identity,
)
from app.singalong.instrumental import remove_instrumental
from app.trim.lyrics_files import move_lyrics

logger = logging.getLogger(__name__)


class ReplacementError(Exception):
    """The file was not replaced; the old one is still in its place."""


@dataclass(frozen=True)
class Replacement:
    """Where the track is now, and the requests that have it."""

    path: Path
    format: AudioFormat
    request_ids: frozenset[str]


async def replace_track_file(
    session_factory: async_sessionmaker[AsyncSession],
    old: Path,
    new: Path,
    music_dir: Path,
) -> Replacement:
    """Put ``new`` (a file outside the library) in the place of ``old``.

    ``new`` gets other tags and stays where it is; the caller removes it.

    Raises:
        ReplacementError: the old file is untouched, or, where both have the
            same name, replaced while its row still tells the old format.
    """
    async with session_factory() as session:
        if not await repository.list_tracks_of_files(session, [str(old)]):
            raise ReplacementError(f"no track has the file {old}")
        trim = await repository.trim_of(session, str(old))
    try:
        target, audio_format = await asyncio.to_thread(_place, old, new, music_dir)
    except (OSError, ValueError, mutagen.MutagenError) as error:
        raise ReplacementError(f"{old.name} not replaced: {error}") from error
    try:
        async with session_factory() as session:
            request_ids = await repository.point_rows_at(
                session, str(old), str(target), format_fields(audio_format)
            )
        if not request_ids:
            raise ReplacementError(f"no track has the file {old} any more")
    except BaseException:
        await _undo(session_factory, old, target)
        raise
    if trim.start_ms:
        await asyncio.to_thread(move_lyrics, target, -trim.start_ms)
    if trim.removed_ms:
        # made of the trimmed track, too short for the whole one
        await asyncio.to_thread(remove_instrumental, target)
    if target != old:
        await _remove_old(session_factory, old, music_dir)
    logger.info("library: %s is %s now", target, audio_format.label())
    return Replacement(target, audio_format, frozenset(request_ids))


async def _undo(
    session_factory: async_sessionmaker[AsyncSession], old: Path, target: Path
) -> None:
    """Take the new file away again, unless the rows point at it already."""
    if target == old:
        return
    async with session_factory() as session:
        used = await repository.list_tracks_of_files(session, [str(target)])
    if not used:
        await asyncio.to_thread(_unlink, target)


async def remove_replaced_files(
    session_factory: async_sessionmaker[AsyncSession], music_dir: Path
) -> None:
    """Remove what an interrupted replacement left beside the better file."""
    async with session_factory() as session:
        paths = await repository.list_replaced_files(session)
    for path in paths:
        await _remove_old(session_factory, Path(path), music_dir)


async def _remove_old(
    session_factory: async_sessionmaker[AsyncSession], old: Path, music_dir: Path
) -> None:
    if not _inside(old, music_dir):
        logger.error("not removed, outside the library: %s", old)
        return
    if not await asyncio.to_thread(_unlink, old):
        return  # still noted: tried again at the next start
    async with session_factory() as session:
        await repository.forget_replaced_file(session, str(old))


def _place(old: Path, new: Path, music_dir: Path) -> tuple[Path, AudioFormat]:
    """Give ``new`` the old tags and a place beside ``old`` (blocking)."""
    if not _inside(old, music_dir):
        raise ValueError("the file is not in the library")
    if new.suffix.lower() not in WRITABLE_SUFFIXES:
        raise ValueError(f"a {new.suffix} file cannot carry the tags")
    same_kind = old.suffix.lower() == new.suffix.lower()
    target = old if same_kind else old.with_suffix(new.suffix.lower())
    if not same_kind and target.exists():
        raise FileExistsError(f"{target.name} is there already")
    _take_over_tags(old, new)
    audio_format = read_audio_format(str(new))
    if audio_format is None:
        raise ValueError("the new file cannot be read")
    hidden = hidden_copy_of(target)
    try:
        shutil.copyfile(new, hidden)
        take_mode_and_owner(old, hidden)
        sync_to_disk(hidden)
        os.replace(hidden, target)
    finally:
        with suppress(OSError):
            hidden.unlink(missing_ok=True)
    return target, audio_format


def _take_over_tags(old: Path, new: Path) -> None:
    identity = read_identity(str(old))
    picture = None
    if embedded_picture(str(new)) is None:
        picture = embedded_picture(str(old))
    # the new file may be linked to one that others still read
    with writable(new) as path:
        write_identity(path, identity)
        if picture is not None:
            write_picture(path, *picture)


def _inside(path: Path, folder: Path) -> bool:
    root, parent = folder.resolve(), path.parent.resolve()
    return root == parent or root in parent.parents


def _unlink(path: Path) -> bool:
    try:
        path.unlink(missing_ok=True)
    except OSError as error:
        logger.warning("cannot remove %s: %s", path, error)
        return False
    return True
