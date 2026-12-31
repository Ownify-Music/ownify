"""A tag written into a linked file must not reach its other links."""

from __future__ import annotations

import hashlib
import os
import subprocess
import time
from pathlib import Path

import pytest

from app.audio.ebur128 import LoudnessMeasurement
from app.audio.replaygain import ReplayGainTagger, compute_gains
from app.config import Settings
from app.pipeline.file_tags_writer import is_tag_copy, remove_leftovers, writable
from app.pipeline.track_tags import TrackTags, fill_missing_tags

_CODECS = {
    ".flac": "flac",
    ".mp3": "libmp3lame",
    ".m4a": "aac",
    ".opus": "libopus",
    ".ogg": "libvorbis",
}


def make_audio(path: Path) -> Path:
    """A one-second sine in the format of ``path``'s suffix."""
    source = ["-f", "lavfi", "-i", "sine=frequency=440:duration=1"]
    subprocess.run(
        ["ffmpeg", "-v", "error", *source, "-c:a", _CODECS[path.suffix], str(path)],
        check=True,
    )
    return path


def sound(path: Path) -> str:
    """The checksum of the encoded audio packets."""
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a", "-c", "copy"]
        + ["-f", "md5", "-"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("suffix", list(_CODECS))
def test_tagging_a_linked_file_leaves_the_other_link_alone(
    tmp_path: Path, suffix: str
) -> None:
    seeding = make_audio(tmp_path / f"seeding{suffix}")
    library = tmp_path / f"01 - Song{suffix}"
    os.link(seeding, library)
    before, before_sound = _digest(seeding), sound(seeding)

    loudness = LoudnessMeasurement(-10.0, -1.0, 3.0)
    gains = compute_gains(loudness, loudness, -18.0)
    ReplayGainTagger(Settings()).write_tags(str(library), gains)

    assert _digest(seeding) == before
    assert _digest(library) != before
    assert sound(library) == before_sound
    assert seeding.stat().st_nlink == library.stat().st_nlink == 1
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        library.name,
        seeding.name,
    ]


def test_missing_names_go_into_the_copy_too(tmp_path: Path) -> None:
    seeding = make_audio(tmp_path / "seeding.flac")
    library = tmp_path / "song.flac"
    os.link(seeding, library)
    before = _digest(seeding)

    assert fill_missing_tags(str(library), TrackTags(title="Song")) == ["title"]
    assert _digest(seeding) == before


def test_a_file_that_needs_nothing_stays_linked(tmp_path: Path) -> None:
    seeding = make_audio(tmp_path / "seeding.flac")
    fill_missing_tags(str(seeding), TrackTags(title="Song"))
    library = tmp_path / "song.flac"
    os.link(seeding, library)

    assert fill_missing_tags(str(library), TrackTags(title="Other")) == []
    assert library.stat().st_nlink == 2


def test_a_single_file_is_written_in_place(tmp_path: Path) -> None:
    file = tmp_path / "song.flac"
    file.write_bytes(b"x")
    with writable(file) as target:
        assert target == str(file)


def test_a_failed_write_keeps_the_original(tmp_path: Path) -> None:
    file = tmp_path / "song.flac"
    file.write_bytes(b"original")
    os.link(file, tmp_path / "other.flac")

    with pytest.raises(RuntimeError), writable(file) as target:
        Path(target).write_bytes(b"half")
        raise RuntimeError("disk full")

    assert file.read_bytes() == b"original"
    assert file.stat().st_nlink == 2
    assert len(list(tmp_path.iterdir())) == 2


def test_only_old_copies_are_removed(tmp_path: Path) -> None:
    old = tmp_path / ".a.ownify-tag.flac"
    fresh = tmp_path / ".b.ownify-tag.flac"
    song = tmp_path / "a.flac"
    for file in (old, fresh, song):
        file.write_bytes(b"x")
    past = time.time() - 7200
    os.utime(old, (past, past))
    os.utime(song, (past, past))

    remove_leftovers(tmp_path, [p.name for p in tmp_path.iterdir()])

    assert sorted(p.name for p in tmp_path.iterdir()) == [fresh.name, song.name]
    assert is_tag_copy(fresh.name) and not is_tag_copy(song.name)
