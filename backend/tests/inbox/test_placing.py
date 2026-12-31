"""Files of the inbox into the library: names, strategies, conflicts."""

import errno
import os
import shutil
from pathlib import Path

import mutagen
import pytest
from tests.inbox.audio import make

from app.inbox import placing
from app.inbox.albums import find_folders, read_folder
from app.inbox.placing import (
    DiskFullError,
    find_existing,
    folder_of,
    free_name,
    place_of,
    put,
    remove_empty,
    same_sound,
)


def _places(root: Path, music: Path) -> list[str]:
    [folder] = find_folders(root)
    return [
        place_of(folder_of(music, album), album, track, index)
        .relative_to(music)
        .as_posix()
        for album in read_folder(folder, root).albums
        for index, track in enumerate(album.tracks, start=1)
    ]


def test_names_in_the_library(tmp_path: Path) -> None:
    inbox = tmp_path / "in"
    make(inbox / "A - B" / "CD1" / "01 - What?.FLAC".lower())
    make(inbox / "A - B" / "CD2" / "02 - x.flac")
    assert _places(inbox, tmp_path / "music") == [
        "A/B/1-01 - what_.flac", "A/B/2-02 - x.flac",
    ]  # fmt: skip


def test_single_tracks_and_missing_numbers(tmp_path: Path) -> None:
    inbox = tmp_path / "in"
    make(inbox / "x" / "a.mp3", title="One", artist="A", album="B")
    make(inbox / "x" / "b.mp3", title="Two", artist="A", album="B")
    make(inbox / "x" / "C - Lone.mp3")
    assert _places(inbox, tmp_path / "music") == [
        "A/B/01 - One.mp3", "A/B/02 - Two.mp3", "C/Singles/Lone.mp3",
    ]  # fmt: skip


def test_a_very_long_title_fits(tmp_path: Path) -> None:
    inbox = tmp_path / "in"
    make(inbox / "x" / "a.mp3", title="Я" * 300, artist="A", album="B")
    [place] = _places(inbox, tmp_path / "music")
    assert len(place.rsplit("/")[-1].encode()) < 230


def test_a_link_leaves_the_original(tmp_path: Path) -> None:
    source = make(tmp_path / "in" / "a.flac")
    target = tmp_path / "music" / "A" / "a.flac"
    assert put(source, target, "hardlink") is False
    assert os.path.samefile(source, target)


def test_another_disk_gets_a_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_link(*_: object) -> None:
        raise OSError(errno.EXDEV, "another disk")

    monkeypatch.setattr(os, "link", no_link)
    source = make(tmp_path / "in" / "a.flac")
    target = tmp_path / "music" / "a.flac"
    put(source, target, "hardlink")
    assert source.exists()
    assert not os.path.samefile(source, target)
    assert put(source, tmp_path / "music" / "b.flac", "move") is True
    assert not source.exists()


def test_a_copy_that_differs_keeps_the_original(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(placing, "_link", lambda *_: False)
    monkeypatch.setattr(placing.filecmp, "cmp", lambda *_, **__: False)
    source = make(tmp_path / "in" / "a.flac")
    with pytest.raises(OSError, match="differs"):
        put(source, tmp_path / "music" / "a.flac", "move")
    assert source.exists()
    assert list((tmp_path / "music").iterdir()) == []


def test_a_full_disk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def full(*_: object) -> None:
        raise OSError(errno.ENOSPC, "full")

    monkeypatch.setattr(shutil, "copyfile", full)
    source = make(tmp_path / "in" / "a.flac")
    with pytest.raises(DiskFullError):
        put(source, tmp_path / "music" / "a.flac", "copy")


def test_nothing_is_overwritten(tmp_path: Path) -> None:
    source = make(tmp_path / "in" / "a.flac")
    target = make(tmp_path / "music" / "a.flac", tone=200)
    before = target.read_bytes()
    for strategy in ("hardlink", "copy", "move"):
        with pytest.raises(FileExistsError):
            put(source, target, strategy)
    assert target.read_bytes() == before
    assert free_name(target).name == "a (2).flac"


def test_the_song_that_is_there_already(tmp_path: Path) -> None:
    there = make(tmp_path / "A" / "01. Song.mp3")
    assert find_existing(tmp_path / "A" / "01 - Song.flac") == there
    assert find_existing(tmp_path / "A" / "02 - Song.flac") is None
    assert find_existing(tmp_path / "A" / "1-01 - Song.flac") == there
    assert find_existing(tmp_path / "B" / "01 - Song.flac", [there]) == there


def test_the_same_sound_with_other_tags(tmp_path: Path) -> None:
    for suffix in (".flac", ".mp3", ".m4a", ".opus"):
        left = make(tmp_path / f"a{suffix}", title="One")
        right = make(tmp_path / f"b{suffix}", title="Another title", artist="X")
        other = make(tmp_path / f"c{suffix}", tone=200, title="One")
        assert mutagen.File(right) is not None
        assert same_sound(left, right), suffix
        assert not same_sound(left, other), suffix


def test_emptied_folders_go(tmp_path: Path) -> None:
    folder = tmp_path / "a" / "b"
    folder.mkdir(parents=True)
    (folder / "Thumbs.db").write_bytes(b"")
    (tmp_path / "a" / "notes.pdf").write_bytes(b"")
    remove_empty(folder, tmp_path)
    assert not folder.exists()
    assert (tmp_path / "a" / "notes.pdf").exists()
    remove_empty(tmp_path, tmp_path)
    assert tmp_path.exists()
