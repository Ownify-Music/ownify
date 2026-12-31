"""Covers of the album folder inside real audio files."""

from __future__ import annotations

import base64
import os
from pathlib import Path

import pytest
from mutagen.flac import FLAC, Picture
from mutagen.id3 import ID3
from mutagen.mp4 import MP4
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis
from tests.pipeline.test_file_tags_writer import make_audio, sound

from app.audio.cover_embedder import CoverEmbedder, folder_cover
from app.config import Settings

JPEG = b"\xff\xd8\xff\xe0" + b"j" * 200
PNG = b"\x89PNG\r\n\x1a\n" + b"p" * 200


def _embedder(mode: str = "imported") -> CoverEmbedder:
    return CoverEmbedder(Settings(COVER_EMBED=mode))


def _picture(path: Path) -> bytes | None:
    if path.suffix == ".flac":
        pictures = FLAC(path).pictures
        return pictures[0].data if pictures else None
    if path.suffix == ".mp3":
        frames = ID3(path).getall("APIC")
        return frames[0].data if frames else None
    if path.suffix == ".m4a":
        covers = MP4(path).get("covr")
        return bytes(covers[0]) if covers else None
    audio = OggOpus(path) if path.suffix == ".opus" else OggVorbis(path)
    blocks = audio.get("metadata_block_picture")
    return Picture(base64.b64decode(blocks[0])).data if blocks else None


@pytest.mark.parametrize("suffix", [".flac", ".mp3", ".m4a", ".opus", ".ogg"])
def test_the_folder_cover_goes_into_the_file(tmp_path: Path, suffix: str) -> None:
    seeding = make_audio(tmp_path / f"seeding{suffix}")
    track = tmp_path / f"01{suffix}"
    os.link(seeding, track)
    (tmp_path / "cover.jpg").write_bytes(JPEG)
    before, before_sound = seeding.read_bytes(), sound(track)

    assert _embedder().embed(str(track)) is True

    assert _picture(track) == JPEG
    assert sound(track) == before_sound
    assert seeding.read_bytes() == before
    # a second run finds the picture and leaves the file alone
    (tmp_path / "cover.jpg").write_bytes(JPEG + b"new")
    assert _embedder().embed(str(track)) is False
    assert _picture(track) == JPEG


def test_a_disc_folder_uses_the_album_cover(tmp_path: Path) -> None:
    for name in ("CD1", "Disc 2", "диск 3", "Live"):
        (tmp_path / name).mkdir()
    (tmp_path / "Folder.PNG").write_bytes(PNG)

    assert folder_cover(tmp_path / "CD1") == tmp_path / "Folder.PNG"
    assert folder_cover(tmp_path / "Disc 2") == tmp_path / "Folder.PNG"
    assert folder_cover(tmp_path / "диск 3") == tmp_path / "Folder.PNG"
    assert folder_cover(tmp_path / "Live") is None


@pytest.mark.parametrize(
    "content", [None, b"<html>not a picture</html>", JPEG + b"x" * (2 * 1024 * 1024)]
)
def test_no_usable_cover_changes_nothing(tmp_path: Path, content: bytes | None) -> None:
    track = make_audio(tmp_path / "01.flac")
    before = track.read_bytes()
    if content is not None:
        (tmp_path / "cover.jpg").write_bytes(content)
    assert _embedder().embed(str(track)) is False
    assert track.read_bytes() == before


def test_a_broken_file_is_only_a_warning(tmp_path: Path) -> None:
    track = tmp_path / "01.flac"
    track.write_bytes(b"junk")
    (tmp_path / "cover.jpg").write_bytes(JPEG)
    assert _embedder().embed(str(track)) is False
    assert track.read_bytes() == b"junk"


def test_the_setting_decides_which_requests_get_covers() -> None:
    assert _embedder().applies_to("link")
    assert not _embedder().applies_to("library")
    assert _embedder("all").applies_to("library")
    assert not _embedder("none").applies_to("link")
