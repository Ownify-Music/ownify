"""Folders of the inbox read into albums and single tracks."""

import os
from pathlib import Path

import pytest
from tests.inbox.audio import make

from app.inbox.albums import VARIOUS_ARTISTS, Reading, find_folders, read_folder


def _read(root: Path) -> list[Reading]:
    return [read_folder(folder, root) for folder in find_folders(root)]


def _only(root: Path) -> Reading:
    [reading] = _read(root)
    return reading


def _summary(reading: Reading) -> list[tuple]:
    return [
        (
            a.artist,
            a.album,
            [(t.disc_number, t.track_number, t.title) for t in a.tracks],
        )
        for a in reading.albums
    ]


def test_tags_come_first(tmp_path: Path) -> None:
    tags = {"artist": "Кино", "album": "Группа крови"}
    make(tmp_path / "x" / "b.flac", title="Two", tracknumber="2/2", **tags)
    make(tmp_path / "x" / "a.mp3", title="One", tracknumber="1", **tags)
    assert _summary(_only(tmp_path)) == [
        ("Кино", "Группа крови", [(None, 1, "One"), (None, 2, "Two")])
    ]


def test_untagged_files_are_named_by_their_names(tmp_path: Path) -> None:
    folder = tmp_path / "Artist - Album (1999) [MP3]"
    make(folder / "01 - One.mp3")
    make(folder / "02 - Two.mp3", title="Track 02", artist="Unknown Artist")
    assert _summary(_only(tmp_path)) == [
        ("Artist", "Album", [(None, 1, "One"), (None, 2, "Two")])
    ]


def test_the_folder_above_names_the_artist(tmp_path: Path) -> None:
    make(tmp_path / "Music" / "Artist" / "1999 - Album" / "01 One.flac")
    assert _summary(_only(tmp_path))[0][:2] == ("Artist", "Album")


def test_broken_tags_are_repaired(tmp_path: Path) -> None:
    def broken(text: str) -> str:
        return text.encode("cp1251").decode("latin-1")

    make(
        tmp_path / "a" / "1.mp3",
        title=broken("Звезда"), artist=broken("Кино"), album=broken("Группа крови"),
    )  # fmt: skip
    assert _summary(_only(tmp_path)) == [
        ("Кино", "Группа крови", [(None, 1, "Звезда")])
    ]


def test_disc_folders_are_one_album(tmp_path: Path) -> None:
    for disc in (1, 2):
        make(
            tmp_path / "Artist - Album" / f"CD{disc}" / "01 - Song.flac",
            tone=disc * 200,
        )
    [reading] = _read(tmp_path)
    [album] = reading.albums
    assert album.multi_disc
    assert [(t.disc_number, t.track_number) for t in album.tracks] == [(1, 1), (2, 1)]


def test_several_albums_in_one_folder(tmp_path: Path) -> None:
    make(tmp_path / "heap" / "a.mp3", title="A", artist="X", album="First")
    make(tmp_path / "heap" / "b.mp3", title="B", artist="Y", album="Second")
    make(tmp_path / "heap" / "Z - Single.mp3")
    assert _summary(_only(tmp_path)) == [
        ("X", "First", [(None, None, "A")]),
        ("Y", "Second", [(None, None, "B")]),
        ("Z", None, [(None, None, "Single")]),
    ]


def test_a_heap_of_songs_is_no_album(tmp_path: Path) -> None:
    for name in ("Queen - Innuendo", "Кино - Пачка сигарет", "Björk - Hunter"):
        make(tmp_path / "rock 90s" / f"{name}.mp3")
    albums = _only(tmp_path).albums
    assert {(a.artist, a.album) for a in albums} == {
        ("Queen", None), ("Кино", None), ("Björk", None),
    }  # fmt: skip


def test_one_song_in_a_folder_is_no_album(tmp_path: Path) -> None:
    make(tmp_path / "loose" / "Someone - A Song.mp3")
    make(tmp_path / "loose" / "Track 01.mp3")
    [album] = _only(tmp_path).albums
    assert (album.artist, album.album) == ("Someone", None)


def test_a_compilation_has_various_artists(tmp_path: Path) -> None:
    for number, artist in enumerate(("One", "Two", "Three"), start=1):
        make(
            tmp_path / "hits" / f"{number}.mp3",
            title=f"Song {number}", artist=artist, album="Hits",
        )  # fmt: skip
    [album] = _only(tmp_path).albums
    assert album.artist == VARIOUS_ARTISTS
    assert [track.artist for track in album.tracks] == ["One", "Two", "Three"]


def test_guests_are_no_compilation(tmp_path: Path) -> None:
    for number, artist in enumerate(
        ("Artist", "Artist feat. A", "Artist & B"), start=1
    ):
        make(tmp_path / "a" / f"{number}.mp3", title="S", artist=artist, album="Solo")
    assert _only(tmp_path).albums[0].artist == "Artist"


def test_a_file_without_an_album_artist_joins_the_others(tmp_path: Path) -> None:
    make(tmp_path / "a" / "1.flac", title="A", artist="X", album="Al", albumartist="X")
    make(tmp_path / "a" / "2.flac", title="B", artist="X feat. Y", album="Al")
    [album] = _only(tmp_path).albums
    assert (album.artist, len(album.tracks)) == ("X", 2)


def test_what_nothing_names_is_unknown(tmp_path: Path) -> None:
    make(tmp_path / "new" / "01.mp3")
    (tmp_path / "new" / "broken.flac").write_bytes(b"no audio")
    reading = _only(tmp_path)
    assert reading.albums == []
    assert [track.path.name for track in reading.unknown] == ["01.mp3"]
    assert [path.name for path in reading.unreadable] == ["broken.flac"]


def test_a_song_with_a_dash_in_an_album(tmp_path: Path) -> None:
    folder = tmp_path / "Artist - Album"
    make(folder / "01 - One.mp3")
    make(folder / "02 - Two.mp3")
    make(folder / "03 - Three - Live.mp3")
    titles = [track.title for track in _only(tmp_path).albums[0].tracks]
    assert titles == ["One", "Two", "Three - Live"]


def test_files_in_the_inbox_itself(tmp_path: Path) -> None:
    make(tmp_path / "Artist - Song.mp3")
    assert _summary(_only(tmp_path)) == [("Artist", None, [(None, None, "Song")])]


@pytest.mark.skipif(os.name == "nt", reason="links need rights on Windows")
def test_links_and_hidden_files_are_left_out(tmp_path: Path) -> None:
    song = make(tmp_path / "outside" / "Artist - Song.mp3")
    inbox = tmp_path / "inbox"
    make(inbox / ".hidden" / "a.mp3")
    make(inbox / "a" / "._Artist - Song.mp3")
    (inbox / "a" / "Artist - Link.mp3").symlink_to(song)
    (inbox / "folder").symlink_to(song.parent)
    assert list(find_folders(inbox)) == []


def test_pipes_and_links_are_no_songs(tmp_path: Path) -> None:
    folder = tmp_path / "album"
    folder.mkdir()
    os.mkfifo(folder / "01.flac")
    (folder / "02.flac").symlink_to("/dev/zero")
    assert list(find_folders(tmp_path)) == []
