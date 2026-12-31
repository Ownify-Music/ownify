"""Lyrics and covers that come with the files."""

from pathlib import Path

import mutagen
import pytest
from mutagen.id3 import ID3, SYLT, USLT
from mutagen.mp4 import MP4
from tests.inbox.audio import make

from app.audio.cover_embedder import write_picture
from app.inbox.belongings import bring_cover, read_lyrics, write_lyrics
from app.lyrics.lyrics_files import as_text
from app.lyrics.word_files import read_words

JPEG = b"\xff\xd8\xff\xe0 a picture"
PNG = b"\x89PNG\r\n\x1a\n a picture"
TIMED = "[00:01.00] One\n[00:02.50] Two\n"


def _shown(song: Path) -> str:
    return as_text(song.with_suffix(".ttml").read_text(encoding="utf-8"))


def test_the_file_beside_wins(tmp_path: Path) -> None:
    song = make(tmp_path / "a.flac", lyrics="inside")
    (tmp_path / "a.txt").write_text("plain", encoding="utf-8")
    assert read_lyrics(song) == "plain"
    (tmp_path / "a.LRC").write_text(TIMED, encoding="utf-8")
    assert read_lyrics(song) == TIMED.strip()


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-16", "cp1251"])
def test_encodings(tmp_path: Path, encoding: str) -> None:
    song = make(tmp_path / "a.mp3")
    (tmp_path / "a.txt").write_bytes("Тёплое место\r\nно улицы".encode(encoding))
    assert read_lyrics(song) == "Тёплое место\nно улицы"


def test_lyrics_inside(tmp_path: Path) -> None:
    flac = make(tmp_path / "a.flac")
    audio = mutagen.File(flac)
    audio["UNSYNCEDLYRICS"] = "vorbis"
    audio.save()
    mp4 = make(tmp_path / "b.m4a")
    audio = MP4(mp4)
    audio["\xa9lyr"] = ["atom"]
    audio.save()
    plain, timed = make(tmp_path / "c.mp3"), make(tmp_path / "d.mp3")
    tags = ID3()
    tags.add(USLT(encoding=3, lang="eng", desc="", text="frame"))
    tags.save(plain)
    tags.add(SYLT(encoding=3, lang="eng", format=2, type=1, desc="",
                  text=[("Two", 2500), ("One", 1000)]))  # fmt: skip
    tags.save(timed)
    assert [read_lyrics(path) for path in (flac, mp4, plain)] == [
        "vorbis", "atom", "frame",
    ]  # fmt: skip
    assert write_lyrics(read_lyrics(timed) or "", timed) == timed.with_suffix(".ttml")
    assert _shown(timed) == TIMED
    assert read_lyrics(make(tmp_path / "e.opus")) is None


def test_lyrics_of_the_library_stay(tmp_path: Path) -> None:
    song = make(tmp_path / "a.flac")
    (tmp_path / "a.txt").write_text("mine", encoding="utf-8")
    assert write_lyrics(TIMED, song) is None
    assert not (tmp_path / "a.ttml").exists()


def test_a_header_alone_is_plain_text(tmp_path: Path) -> None:
    song = make(tmp_path / "a.flac")
    assert write_lyrics("One\nTwo", song) == tmp_path / "a.txt"


def test_covers(tmp_path: Path) -> None:
    beside, inside = make(tmp_path / "in" / "a.flac"), make(tmp_path / "in2" / "a.mp3")
    (tmp_path / "in" / "Folder.JPG").write_bytes(JPEG)
    write_picture(str(inside), PNG, "image/png")
    for name in ("one", "two", "three"):
        (tmp_path / name).mkdir()
    assert bring_cover([inside, beside], tmp_path / "one") == tmp_path / "one/cover.jpg"
    assert bring_cover([inside], tmp_path / "two") == tmp_path / "two/cover.png"
    assert bring_cover([beside], tmp_path / "two") is None
    assert bring_cover([make(tmp_path / "x.ogg")], tmp_path / "three") is None


def test_times_of_words(tmp_path: Path) -> None:
    source, song = tmp_path / "in.flac", tmp_path / "out.flac"
    source.with_suffix(".lrc").write_text(TIMED, "utf-8")
    source.with_suffix(".elrc").write_text(
        "[00:01.00] <00:01.00> One <00:01.50>   <00:01.60> more <00:02.00>\n", "utf-8"
    )
    text = read_lyrics(source) or ""
    assert write_lyrics(text, song) == song.with_suffix(".ttml")
    assert _shown(song) == "[00:01.00] One more\n"
    [line] = read_words(song) or []
    assert [(word.start_ms, word.text) for word in line.words] == [
        (1000, "One "),
        (1600, "more"),
    ]


def test_ttml_comes_as_it_is(tmp_path: Path) -> None:
    source, song = tmp_path / "in.flac", tmp_path / "out.flac"
    timed = (
        '<tt xmlns="http://www.w3.org/ns/ttml"><body><div>'
        '<p begin="1s" end="2s" singer="v1">One</p></div></body></tt>'
    )
    source.with_suffix(".lrc").write_text("[00:09.00] Else", "utf-8")
    source.with_suffix(".ttml").write_text(timed, "utf-8")
    text = read_lyrics(source) or ""
    assert write_lyrics(text, song) == song.with_suffix(".ttml")
    assert song.with_suffix(".ttml").read_text("utf-8") == f"{timed}\n"
    # nothing in it has a time: a text like any other
    song = tmp_path / "plain.flac"
    text = timed.replace(' begin="1s" end="2s"', "")
    assert write_lyrics(text, song) == song.with_suffix(".txt")
    assert song.with_suffix(".txt").read_text("utf-8") == "One\n"


def test_a_link_beside_a_song_is_not_followed(tmp_path: Path) -> None:
    secret = tmp_path / "environ"
    secret.write_text("TOKEN=1")
    picture = tmp_path / "picture"
    picture.write_bytes(b"\xff\xd8\xffx")
    folder, library = tmp_path / "in", tmp_path / "library"
    folder.mkdir()
    library.mkdir()
    song = folder / "song.flac"
    song.write_bytes(b"")
    song.with_suffix(".lrc").symlink_to(secret)
    (folder / "cover.jpg").symlink_to(picture)
    assert read_lyrics(song) is None
    assert bring_cover([song], library) is None
