"""Files that lead elsewhere, never end or unpack to gigabytes."""

from __future__ import annotations

import os
import struct
import zlib
from pathlib import Path

import mutagen
import pytest
from mutagen.id3 import ID3

from app.core.untrusted_files import read_regular_file


def test_only_a_plain_file_of_the_size_is_read(tmp_path: Path) -> None:
    file = tmp_path / "a.lrc"
    file.write_bytes(b"12345")
    assert read_regular_file(file, 5) == b"12345"
    assert read_regular_file(file, 4) is None

    link, pipe = tmp_path / "link.lrc", tmp_path / "pipe.lrc"
    link.symlink_to(file)
    os.mkfifo(pipe)
    with pytest.raises(OSError):
        read_regular_file(link, 5)
    assert read_regular_file(pipe, 5) is None  # and does not wait
    with pytest.raises(OSError):
        read_regular_file(tmp_path / "nothing", 5)


def _tag(version: int, text: bytes) -> bytes:
    """An ID3 tag whose title is compressed."""
    packed = struct.pack(">L", len(text) + 1) + zlib.compress(b"\x03" + text, 9)
    flags = 0x0008 | 0x0001 if version == 4 else 0x0080

    def synchsafe(number: int) -> bytes:
        return bytes(number >> shift & 0x7F for shift in (21, 14, 7, 0))

    size = synchsafe(len(packed)) if version == 4 else struct.pack(">L", len(packed))
    frame = b"TIT2" + size + struct.pack(">H", flags) + packed
    return b"ID3" + bytes((version, 0, 0)) + synchsafe(len(frame)) + frame


@pytest.mark.parametrize("version", [3, 4])
def test_a_compressed_tag_unpacks_to_what_it_may(tmp_path: Path, version: int) -> None:
    file = tmp_path / "a.mp3"
    file.write_bytes(_tag(version, b"An ordinary title"))
    assert str(ID3(file)["TIT2"]) == "An ordinary title"

    file.write_bytes(_tag(version, b"a" * 50_000_000) + b"\0" * 4096)
    assert file.stat().st_size < 60_000
    assert "TIT2" not in ID3(file)
    try:
        audio = mutagen.File(file)
    except mutagen.MutagenError:
        return
    assert audio is None or "TIT2" not in (audio.tags or {})
