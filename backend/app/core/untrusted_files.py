"""Reading what others put into a folder.

A file of a shared folder may be a link to somewhere else, a pipe that never
ends or a tag that unpacks to gigabytes. :func:`read_regular_file` reads
none of the first two, :func:`limit_tag_compression` keeps the tag reader
from the third.
"""

from __future__ import annotations

import os
import stat
import zlib
from pathlib import Path
from types import SimpleNamespace

import mutagen.id3._frames as id3_frames

#: No text or number of a tag shrinks to less than this part of itself.
_LARGEST_RATIO = 32


def read_regular_file(path: Path, limit: int) -> bytes | None:
    """The content of a plain file; ``None`` for a link, a pipe, a larger one.

    Blocking.

    Raises:
        OSError: it cannot be opened or read; also for a link.
    """
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as file:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            return None
        data = file.read(limit + 1)
    return data if len(data) <= limit else None


def _unpack(data: bytes) -> bytes:
    unpacking = zlib.decompressobj()
    unpacked = unpacking.decompress(data, max(1, _LARGEST_RATIO * len(data)))
    if not unpacking.eof:
        raise zlib.error("incomplete, or far larger than it says")
    return unpacked


def limit_tag_compression() -> None:
    """Make ``mutagen`` skip compressed ID3 frames that unpack to far too much.

    The frame counts as damaged, like any other it cannot read. Applies to
    every reader of the process, however the file is opened.
    """
    id3_frames.zlib = SimpleNamespace(decompress=_unpack, error=zlib.error)
