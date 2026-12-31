"""Put the files of the inbox into the library.

A file appears under its final name in one step, so neither a stop nor a
library server ever sees half of it. The library's file is written to
afterwards (tags, loudness); a hard link is taken only when that is possible
without touching the original (:func:`app.pipeline.file_tags_writer.writable`).
"""

from __future__ import annotations

import errno
import filecmp
import logging
import os
import re
import shutil
import subprocess
from collections.abc import Iterable
from contextlib import suppress
from pathlib import Path
from typing import Literal

from app.core.journal import record
from app.inbox.albums import IncomingAlbum, IncomingTrack
from app.inbox.file_names import read_file_name
from app.library.audio_files import AUDIO_SUFFIXES, is_instrumental
from app.library.names import fold
from app.pipeline.file_importer import album_folder, safe_component, track_filename
from app.pipeline.file_tags_writer import hidden_copy_of, sync_to_disk

logger = logging.getLogger(__name__)

Strategy = Literal["hardlink", "copy", "move"]
OnConflict = Literal["skip", "replace", "keep_both"]

SINGLES = "Singles"
# names in bytes; file systems allow 255, a copy in progress needs a longer one
_TITLE_BYTES = 180
_COMPARE_SECONDS = 120
_COPY_NUMBER = re.compile(r"(?P<name>.*) \((?P<number>[2-9])\)")


class DiskFullError(Exception):
    """There is no space for the next file."""


class DifferentCopyError(OSError):
    """What was written is not what was read; the original stays."""


# ─── Where ────────────────────────────────────────────────────────────────────


def folder_of(music_dir: Path, album: IncomingAlbum) -> Path:
    return album_folder(music_dir, album.artist, album.album or SINGLES)


def place_of(
    folder: Path, album: IncomingAlbum, track: IncomingTrack, index: int
) -> Path:
    """The path of a track; ``index`` is its number when nothing tells one."""
    title = _shortened(track.title or track.path.stem)
    suffix = track.path.suffix.lower()
    if album.album is None:
        return folder / f"{safe_component(title)}{suffix}"
    disc = (track.disc_number or 1) if album.multi_disc else None
    number = track.track_number or index
    return folder / track_filename(title, number, suffix, disc_number=disc)


def _shortened(title: str) -> str:
    raw = title.encode("utf-8")
    if len(raw) <= _TITLE_BYTES:
        return title
    return raw[:_TITLE_BYTES].decode("utf-8", errors="ignore").rstrip()


def find_existing(target: Path, known: Iterable[Path] = ()) -> Path | None:
    """The library's file of the same song: this name, or this number and title.

    ``known`` are files of the same album elsewhere in the library.
    """
    wanted = _song(target)
    candidates = [*_audio_in(target.parent), *known]
    same_name = [path for path in candidates if path.name == target.name]
    for path in (*same_name, *candidates):
        if _song(path) == wanted and path.exists():
            return path
    return None


def find_among(target: Path, taken: Iterable[Path]) -> Path | None:
    """The file of the same song among those that are on their way."""
    wanted = _song(target)
    return next((path for path in taken if _song(path) == wanted), None)


def has_audio(folder: Path) -> bool:
    return bool(_audio_in(folder))


def _song(path: Path) -> tuple[int, int | None, str]:
    name = read_file_name(path.stem, numbered=True)
    title = fold(" - ".join(name.parts)) or path.stem.casefold()
    return name.disc_number or 1, name.track_number, title


def _audio_in(folder: Path) -> list[Path]:
    try:
        return sorted(
            path
            for path in folder.iterdir()
            if path.suffix.lower() in AUDIO_SUFFIXES
            and not path.name.startswith(".")
            and not is_instrumental(path)
        )
    except OSError:
        return []


def same_sound(left: Path, right: Path) -> bool:
    """Whether two files hold the same audio, whatever their tags say.

    Blocking. The encoded audio is compared, not the bytes of the files: the
    library's file has other tags as soon as it is imported.
    """
    if left.suffix.lower() != right.suffix.lower():
        return False
    try:
        if os.path.samefile(left, right):
            return True
    except OSError:
        return False
    first = _sound_hash(left)
    return first is not None and first == _sound_hash(right)


def _sound_hash(path: Path) -> str | None:
    command = [
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
        "-map", "0:a:0", "-c", "copy", "-f", "hash", "-hash", "md5", "-",
    ]  # fmt: skip
    try:
        done = subprocess.run(
            command, capture_output=True, timeout=_COMPARE_SECONDS, check=True
        )
    except (OSError, subprocess.SubprocessError) as error:
        logger.warning("inbox: the audio of %s was not compared: %s", path, error)
        return None
    return done.stdout.decode("ascii", errors="replace").strip() or None


def free_name(target: Path) -> Path:
    """``Title (2).flac`` for the second file of a name."""
    path = next_name(target)
    while path.exists():
        path = next_name(path)
    return path


def next_name(path: Path) -> Path:
    """``Title (3).flac`` after ``Title (2).flac``."""
    match = _COPY_NUMBER.fullmatch(path.stem)
    if match is None:
        return path.with_stem(f"{path.stem} (2)")
    return path.with_stem(f"{match['name']} ({int(match['number']) + 1})")


# ─── How ──────────────────────────────────────────────────────────────────────


def put(source: Path, target: Path, strategy: Strategy) -> bool:
    """Bring ``source`` to ``target``; whether the original is gone.

    Blocking. ``move`` deletes the original only after the file is in the
    library, a copy only after it was compared with it; an original that
    cannot be deleted stays.

    Raises:
        DiskFullError: nothing was written.
        OSError: nothing was written.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(errno.EEXIST, "is there already", str(target))
    linked = strategy != "copy" and _link(source, target)
    if not linked:
        _copy(source, target, compare=strategy == "move")
    record("file_written", what="audio", path=str(target))
    if strategy != "move":
        return False
    try:
        source.unlink()
    except OSError as error:
        logger.warning("inbox: %s was imported but not removed: %s", source, error)
        return False
    return True


def _link(source: Path, target: Path) -> bool:
    # somebody else's file would stay somebody else's in the library
    if hasattr(os, "geteuid") and source.stat().st_uid != os.geteuid():
        return False
    try:
        os.link(source, target)
    except FileExistsError:
        raise
    except OSError:  # another disk, or one without links
        return False
    return True


def _copy(source: Path, target: Path, *, compare: bool) -> None:
    hidden = hidden_copy_of(target)
    try:
        shutil.copyfile(source, hidden)
        sync_to_disk(hidden)
        if compare and not filecmp.cmp(source, hidden, shallow=False):
            raise DifferentCopyError(errno.EIO, "the copy differs", str(source))
        with suppress(OSError):
            shutil.copystat(source, hidden)
            os.chmod(hidden, 0o644)
        os.replace(hidden, target)
    except OSError as error:
        if error.errno in (errno.ENOSPC, errno.EDQUOT):
            raise DiskFullError(str(target)) from error
        raise
    finally:
        with suppress(OSError):
            hidden.unlink(missing_ok=True)


# what file managers leave in every folder
_CLUTTER = re.compile(r"^(?:\.ds_store|thumbs\.db|desktop\.ini|\._.*)$", re.IGNORECASE)


def remove_empty(folder: Path, root: Path) -> None:
    """Remove a folder a move has emptied, and those above it below ``root``."""
    while folder != root and root in folder.parents:
        try:
            left = list(folder.iterdir())
            if any(not _CLUTTER.match(path.name) for path in left):
                return
            for path in left:
                path.unlink()
            folder.rmdir()
        except OSError:
            return
        folder = folder.parent
