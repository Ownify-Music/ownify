"""A lyrics file taken apart for reading."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.lyrics import lyrics_reader
from app.lyrics.lyrics_reader import read_lyrics


def _read(folder: Path, name: str, content: str):
    path = folder / name
    path.write_text(content, encoding="utf-8")
    return read_lyrics(str(path), folder)


def test_a_bilingual_file_with_times(tmp_path: Path) -> None:
    found = _read(
        tmp_path,
        "a.lrc",
        "[ti:Song]\n[00:12.30] AC / DC forever / AC / DC навсегда\n"
        "[00:15.00]\n[00:20.00] 風 (kaze) / ветер\n[00:25.00] La la\n",
    )
    assert found is not None
    assert found.kind == "synced"
    assert [line[:3] for line in found.lines[1:]] == [
        (15_000, "", None),
        (20_000, "風 (kaze)", "ветер"),
        (25_000, "La la", None),
    ]
    assert found.lines[0].time_ms == 12_300


def test_a_file_in_one_language_keeps_its_slashes(tmp_path: Path) -> None:
    found = _read(tmp_path, "a.lrc", "[00:01.00] AC / DC\n[00:02.00] b\n[00:03.00] c")
    assert found is not None
    assert [line.text for line in found.lines] == ["AC / DC", "b", "c"]
    assert all(line.translation is None for line in found.lines)


def test_plain_lyrics_keep_their_verses(tmp_path: Path) -> None:
    found = _read(tmp_path, "a.txt", "\ufeffone\n\ntwo \n\n")
    assert found is not None
    assert found.kind == "plain"
    assert found.lines == [
        (None, "one", None, 0),
        (None, "", None, 1),
        (None, "two", None, 2),
    ]


def test_nothing_to_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert read_lyrics(None, tmp_path) is None
    assert read_lyrics(str(tmp_path / "gone.lrc"), tmp_path) is None
    assert _read(tmp_path, "empty.lrc", "[00:01.00]\n") is None
    monkeypatch.setattr(lyrics_reader, "MAX_FILE_BYTES", 3)
    assert _read(tmp_path, "large.txt", "a long text") is None


def test_only_files_of_the_library_are_read(tmp_path: Path) -> None:
    music = tmp_path / "music"
    music.mkdir()
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    assert read_lyrics(str(tmp_path / "secret.txt"), music) is None
    assert read_lyrics(str(music / ".." / "secret.txt"), music) is None
