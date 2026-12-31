"""Unit tests of the FileImporter."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.config import Settings
from app.pipeline.file_importer import FileImporter

TAG_KEYS = {"title", "track", "track_number", "duration", "disc", "disc_total"}


class _FakeTag:
    """Minimal stand-in for a ``tinytag`` tag object."""

    def __init__(
        self,
        title=None,
        track=None,
        track_number=None,
        duration=None,
        disc=None,
        disc_total=None,
    ) -> None:
        self.title = title
        self.track = track if track is not None else track_number
        self.track_number = track_number
        self.duration = duration
        self.disc = disc
        self.disc_total = disc_total


class _FakeTinyTag:
    """Stand-in for ``tinytag.TinyTag`` with configurable per-file metadata."""

    tags: dict = {}

    @classmethod
    def get(cls, file_path, *args, **kwargs):
        values = cls.tags
        if values:
            if str(file_path) in values:
                return _FakeTag(**values[str(file_path)])
            if any(key in TAG_KEYS for key in values):
                return _FakeTag(**values)
        return _FakeTag()


def _make_importer(tmp_path: Path) -> FileImporter:
    """Build a FileImporter rooted under the pytest temp directory."""
    settings = Settings(music_dir=str(tmp_path / "music"))
    return FileImporter(settings)


def _install_fake_tags(monkeypatch: pytest.MonkeyPatch, tags: dict) -> None:
    """Replace tinytag with a fake that returns the provided tag values."""
    _FakeTinyTag.tags = tags
    monkeypatch.setattr("app.pipeline.file_importer.TinyTag", _FakeTinyTag)


@pytest.mark.asyncio
async def test_import_files_hardlinks_and_reads_metadata(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_tags(
        monkeypatch,
        {"title": "Airbag", "track_number": 1, "duration": 225.5},
    )
    source = tmp_path / "airbag.flac"
    source.write_bytes(b"flac-data")
    importer = _make_importer(tmp_path)

    tracks = await importer.import_files(
        [str(source)],
        artist="Radiohead",
        album="OK Computer",
        request_id="req-1",
    )

    assert len(tracks) == 1
    track = tracks[0]

    expected = tmp_path / "music" / "Radiohead" / "OK Computer" / "01 - Airbag.flac"
    assert track.file_path == str(expected)

    assert track.title == "Airbag"
    assert track.track_number == 1
    assert track.duration == 225

    destination = Path(track.file_path)
    assert destination.exists()
    assert os.stat(source).st_ino == destination.stat().st_ino


@pytest.mark.asyncio
async def test_import_files_falls_back_to_move_when_hardlink_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_tags(
        monkeypatch,
        {"title": "Airbag", "track_number": 1, "duration": 225.0},
    )

    def _raise_cross_device(source: str, destination: str) -> None:
        raise OSError("cross-device link")

    monkeypatch.setattr("app.pipeline.file_importer.os.link", _raise_cross_device)
    source = tmp_path / "airbag.flac"
    source.write_bytes(b"flac-data")
    importer = _make_importer(tmp_path)

    tracks = await importer.import_files(
        [str(source)],
        artist="Radiohead",
        album="OK Computer",
        request_id="req-2",
    )

    assert not source.exists()
    assert Path(tracks[0].file_path).exists()


@pytest.mark.asyncio
async def test_import_files_creates_directories_and_sanitizes_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_tags(
        monkeypatch,
        {"title": "Track", "track_number": 1, "duration": None},
    )
    source = tmp_path / "track.flac"
    source.write_bytes(b"data")
    importer = _make_importer(tmp_path)

    tracks = await importer.import_files(
        [str(source)],
        artist="Artist / Band",
        album="Album: Vol.1?",
        request_id="req-3",
    )

    destination_dir = tmp_path / "music" / "Artist _ Band" / "Album_ Vol.1_"
    assert destination_dir.is_dir()
    assert Path(tracks[0].file_path).parent == destination_dir


@pytest.mark.asyncio
async def test_import_files_multiple_tracks_uses_each_file_metadata(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_one = tmp_path / "one.flac"
    source_two = tmp_path / "two.flac"
    source_one.write_bytes(b"data-1")
    source_two.write_bytes(b"data-2")
    _install_fake_tags(
        monkeypatch,
        {
            str(source_one): {
                "title": "Track One",
                "track_number": 1,
                "duration": 180.0,
            },
            str(source_two): {
                "title": "Track Two",
                "track_number": 2,
                "duration": 200.0,
            },
        },
    )
    importer = _make_importer(tmp_path)

    tracks = await importer.import_files(
        [str(source_one), str(source_two)],
        artist="Radiohead",
        album="OK Computer",
        request_id="req-4",
    )

    assert {track.title for track in tracks} == {"Track One", "Track Two"}
    assert {track.track_number for track in tracks} == {1, 2}
    dest_names = {Path(track.file_path).name for track in tracks}
    assert dest_names == {"01 - Track One.flac", "02 - Track Two.flac"}


@pytest.mark.asyncio
async def test_import_single_track_uses_provided_title_and_number(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_tags(
        monkeypatch,
        {"title": "Paranoid Android", "track_number": 2, "duration": 387.0},
    )
    source = tmp_path / "track.flac"
    source.write_bytes(b"data")
    importer = _make_importer(tmp_path)

    track = await importer.import_single_track(
        str(source),
        artist="Radiohead",
        album="OK Computer",
        track_title="Paranoid Android",
        track_number=2,
    )

    expected = (
        tmp_path / "music" / "Radiohead" / "OK Computer" / "02 - Paranoid Android.flac"
    )
    assert track.file_path == str(expected)
    assert track.title == "Paranoid Android"
    assert track.track_number == 2
    assert track.duration == 387


@pytest.mark.asyncio
async def test_import_single_track_hardlinks_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_tags(
        monkeypatch,
        {"title": "Airbag", "track_number": 1, "duration": 225.5},
    )
    source = tmp_path / "airbag.flac"
    source.write_bytes(b"data")
    importer = _make_importer(tmp_path)

    track = await importer.import_single_track(
        str(source),
        artist="Radiohead",
        album="OK Computer",
        track_title="Airbag",
        track_number=1,
    )

    destination = Path(track.file_path)
    assert destination.exists()
    assert os.stat(source).st_ino == destination.stat().st_ino


@pytest.mark.asyncio
async def test_import_files_falls_back_to_stem_and_index_without_tags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_tags(
        monkeypatch,
        {"title": None, "track_number": None, "duration": None},
    )
    source = tmp_path / "mystery.flac"
    source.write_bytes(b"data")
    importer = _make_importer(tmp_path)

    tracks = await importer.import_files(
        [str(source)],
        artist="Radiohead",
        album="OK Computer",
        request_id="req-5",
    )

    assert tracks[0].title == "mystery"
    assert tracks[0].track_number == 1
    assert tracks[0].duration == 0


@pytest.mark.asyncio
async def test_import_files_survives_tinytag_parse_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class _BrokenTinyTag:
        @staticmethod
        def get(file_path, *args, **kwargs):
            raise ValueError("corrupt file")

    monkeypatch.setattr("app.pipeline.file_importer.TinyTag", _BrokenTinyTag)
    source = tmp_path / "broken.flac"
    source.write_bytes(b"data")
    importer = _make_importer(tmp_path)

    tracks = await importer.import_files(
        [str(source)],
        artist="Radiohead",
        album="OK Computer",
        request_id="req-6",
    )

    assert tracks[0].title == "broken"
    assert Path(tracks[0].file_path).exists()


@pytest.mark.asyncio
async def test_import_files_does_not_overwrite_existing_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_tags(
        monkeypatch,
        {"title": "Airbag", "track_number": 1, "duration": 225.0},
    )
    source = tmp_path / "airbag.flac"
    source.write_bytes(b"source-data")
    destination_dir = tmp_path / "music" / "Radiohead" / "OK Computer"
    destination_dir.mkdir(parents=True)
    destination = destination_dir / "01 - Airbag.flac"
    destination.write_bytes(b"existing-data")
    importer = _make_importer(tmp_path)

    tracks = await importer.import_files(
        [str(source)],
        artist="Radiohead",
        album="OK Computer",
        request_id="req-7",
    )

    assert destination.read_bytes() == b"existing-data"
    assert tracks[0].file_path == str(destination)


@pytest.mark.asyncio
async def test_import_files_prefixes_disc_for_multi_disc_releases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Equal track numbers on different discs land in distinct files."""
    disc_one = tmp_path / "cd1-intro.flac"
    disc_two = tmp_path / "cd2-intro.flac"
    disc_one.write_bytes(b"disc-one")
    disc_two.write_bytes(b"disc-two")
    _install_fake_tags(
        monkeypatch,
        {
            str(disc_one): {"title": "Intro", "track_number": 1, "disc": "1/2"},
            str(disc_two): {"title": "Intro", "track_number": 1, "disc": "2/2"},
        },
    )

    tracks = await _make_importer(tmp_path).import_files(
        [str(disc_one), str(disc_two)],
        artist="Artist",
        album="Deluxe",
        request_id="req-1",
    )

    album_dir = tmp_path / "music" / "Artist" / "Deluxe"
    assert [track.file_path for track in tracks] == [
        str(album_dir / "1-01 - Intro.flac"),
        str(album_dir / "2-01 - Intro.flac"),
    ]
    assert [track.disc_number for track in tracks] == [1, 2]
    assert (album_dir / "1-01 - Intro.flac").read_bytes() == b"disc-one"
    assert (album_dir / "2-01 - Intro.flac").read_bytes() == b"disc-two"


@pytest.mark.asyncio
async def test_import_files_announced_multi_disc_defaults_missing_disc_to_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A disc total of 2+ marks the release multi-disc even on disc 1 only."""
    source = tmp_path / "intro.flac"
    source.write_bytes(b"data")
    _install_fake_tags(
        monkeypatch, {"title": "Intro", "track_number": 3, "disc_total": 2}
    )

    (track,) = await _make_importer(tmp_path).import_files(
        [str(source)], artist="Artist", album="Deluxe", request_id="req-1"
    )

    assert track.file_path.endswith("1-03 - Intro.flac")
    assert track.disc_number == 1


@pytest.mark.asyncio
async def test_import_files_single_disc_keeps_plain_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A single-disc release keeps the plain ``NN - Title`` naming."""
    source = tmp_path / "airbag.flac"
    source.write_bytes(b"data")
    _install_fake_tags(
        monkeypatch, {"title": "Airbag", "track_number": 1, "disc": "1/1"}
    )

    (track,) = await _make_importer(tmp_path).import_files(
        [str(source)], artist="Radiohead", album="OK Computer", request_id="req-1"
    )

    assert track.file_path.endswith(os.sep + "01 - Airbag.flac")
    assert track.disc_number == 1


# ─── Album already in the library ────────────────────────────────────────────


def _write_files(directory: Path, names: list[str]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        (directory / name).write_bytes(b"audio")


@pytest.mark.asyncio
async def test_scan_complete_album_reads_the_sanitized_import_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The scan looks where import_files writes: sanitized artist/album names."""
    album_dir = tmp_path / "music" / "AC_DC" / "Back In Black_ Live"
    _write_files(album_dir, ["01 - Hells Bells.flac", "02 - Shoot.flac", "cover.jpg"])
    _install_fake_tags(
        monkeypatch,
        {
            str(album_dir / "01 - Hells Bells.flac"): {
                "title": "Hells Bells",
                "track": 1,
            },
            str(album_dir / "02 - Shoot.flac"): {"title": "Shoot", "track": 2},
        },
    )
    importer = _make_importer(tmp_path)

    tracks = await importer.scan_complete_album("AC/DC", "Back In Black: Live")

    assert [(t.title, t.track_number) for t in tracks] == [
        ("Hells Bells", 1),
        ("Shoot", 2),
    ]
    assert tracks[0].file_path == str(album_dir / "01 - Hells Bells.flac")


@pytest.mark.asyncio
async def test_scan_complete_album_ignores_a_lone_track(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A file left by an earlier single-track request is not an album."""
    album_dir = tmp_path / "music" / "Radiohead" / "OK Computer"
    _write_files(album_dir, ["05 - Let Down.flac"])
    _install_fake_tags(monkeypatch, {"title": "Let Down", "track": 5})

    assert (
        await _make_importer(tmp_path).scan_complete_album("Radiohead", "OK Computer")
        == []
    )


@pytest.mark.asyncio
async def test_scan_complete_album_rejects_gaps_and_accepts_multi_disc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gap_dir = tmp_path / "music" / "A" / "Gap"
    _write_files(gap_dir, ["01 - a.flac", "03 - c.flac"])
    disc_dir = tmp_path / "music" / "A" / "Deluxe"
    _write_files(disc_dir, ["1-01 - a.flac", "1-02 - b.flac", "2-01 - c.flac"])
    _install_fake_tags(
        monkeypatch,
        {
            str(gap_dir / "01 - a.flac"): {"track": 1},
            str(gap_dir / "03 - c.flac"): {"track": 3},
            str(disc_dir / "1-01 - a.flac"): {"track": 1, "disc": 1},
            str(disc_dir / "1-02 - b.flac"): {"track": 2, "disc": 1},
            str(disc_dir / "2-01 - c.flac"): {"track": 1, "disc": 2},
        },
    )
    importer = _make_importer(tmp_path)

    assert await importer.scan_complete_album("A", "Gap") == []
    deluxe = await importer.scan_complete_album("A", "Deluxe")
    assert [(t.disc_number, t.track_number) for t in deluxe] == [
        (1, 1),
        (1, 2),
        (2, 1),
    ]


@pytest.mark.asyncio
async def test_scan_complete_album_missing_directory_is_empty(tmp_path: Path) -> None:
    importer = _make_importer(tmp_path)

    assert await importer.scan_complete_album("Nobody", "Nothing") == []
    assert not (tmp_path / "music" / "Nobody").exists()


# ─── Filesystem work off the event loop ──────────────────────────────────────


@pytest.mark.asyncio
async def test_import_moves_files_on_a_worker_thread(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import shutil
    import threading

    _install_fake_tags(monkeypatch, {"title": "Airbag", "track_number": 1})
    loop_thread = threading.get_ident()
    threads: list[int] = []
    real_move = shutil.move

    def _raise_cross_device(source: str, destination: str) -> None:
        raise OSError("cross-device link")

    def _move(source: str, destination: str) -> str:
        threads.append(threading.get_ident())
        return real_move(source, destination)

    monkeypatch.setattr("app.pipeline.file_importer.os.link", _raise_cross_device)
    monkeypatch.setattr("app.pipeline.file_importer.shutil.move", _move)
    source = tmp_path / "airbag.flac"
    source.write_bytes(b"flac-data")
    importer = _make_importer(tmp_path)

    await importer.import_files(
        [str(source)], artist="Radiohead", album="OK Computer", request_id="req-t"
    )
    second = tmp_path / "second.flac"
    second.write_bytes(b"flac-data")
    await importer.import_single_track(
        str(second), "Radiohead", "OK Computer", "Two", 2
    )

    assert len(threads) == 2
    assert loop_thread not in threads


@pytest.mark.asyncio
async def test_import_files_reads_the_disc_from_untagged_disc_folders(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``CD 1`` / ``Disc 2`` folders give the disc when the tags have none."""
    first = tmp_path / "CD 1" / "01 - Intro.flac"
    second = tmp_path / "Disc 2" / "01 - Intro.flac"
    for path in (first, second):
        path.parent.mkdir()
        path.write_bytes(path.parent.name.encode())
    _install_fake_tags(monkeypatch, {"title": "Intro", "track_number": 1})

    tracks = await _make_importer(tmp_path).import_files(
        [str(first), str(second)], artist="Artist", album="Deluxe", request_id="r"
    )

    assert [Path(t.file_path).name for t in tracks] == [
        "1-01 - Intro.flac",
        "2-01 - Intro.flac",
    ]
    assert [t.disc_number for t in tracks] == [1, 2]
