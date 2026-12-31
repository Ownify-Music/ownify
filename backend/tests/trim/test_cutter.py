"""Cutting real files of every format."""

from __future__ import annotations

import subprocess
from pathlib import Path

import mutagen
import pytest
from mutagen.flac import FLAC, Picture
from mutagen.id3 import APIC, CHAP, ID3, SYLT, TIT2, TLEN, TXXX, USLT
from mutagen.mp4 import MP4, MP4Cover, MP4FreeForm
from tests.trim.sounds import CODECS, make, samples

from app.core.errors import AudioAnalysisError
from app.trim import cutter
from app.trim.cutter import TrimError, can_cut, cut_file
from app.trim.waveform import read_waveform

LYRICS = "[00:00.50]Gone\n[00:03.00]Stays\n[00:09.50]Late\n"
MOVED = "[00:01.00]Stays\n"
RATE = 44100


@pytest.mark.parametrize("suffix", CODECS)
async def test_the_chosen_part_is_kept(tmp_path: Path, suffix: str) -> None:
    song = make(tmp_path / f"song{suffix}", sound=10)
    before = song.read_bytes()

    cut = await cut_file(song, 2000, 8000, 60)

    assert abs(cut.duration_ms - 6000) < 100
    assert abs(mutagen.File(cut.path).info.length - 6) < 0.1
    assert cut.path.name == f".song.ownify-tag{suffix}"
    assert cut.format.codec == mutagen_codec(suffix)
    # nobody has moved it yet
    assert song.read_bytes() == before


def mutagen_codec(suffix: str) -> str:
    return {".m4a": "aac", ".ogg": "vorbis"}.get(suffix, suffix[1:])


@pytest.mark.parametrize(
    ("name", "codec"),
    [
        ("16.flac", ["-c:a", "flac", "-sample_fmt", "s16"]),
        ("24.flac", ["-c:a", "flac", "-sample_fmt", "s32"]),
        ("alac.m4a", ["-c:a", "alac"]),
    ],
)
async def test_lossless_files_keep_every_sample(
    tmp_path: Path, name: str, codec: list[str]
) -> None:
    song = make(tmp_path / name, codec=codec)
    cut = await cut_file(song, 1500, 7250, 60)
    first, last = (at * RATE // 1000 * 4 for at in (1500, 7250))
    kept = samples(cut.path)
    # the start in ms falls between two samples, so take the nearest
    whole = samples(song)
    assert len(kept) == round(5.75 * RATE) * 4 or abs(len(kept) - (last - first)) <= 4
    assert kept in (whole[first : first + len(kept)], whole[first + 4 :][: len(kept)])
    assert cut.format.lossless


async def test_flac_tags_cover_and_lyrics(tmp_path: Path) -> None:
    song = make(tmp_path / "song.flac", sound=10)
    audio = FLAC(song)
    audio["title"] = "Song"
    audio["artist"] = ["One", "Two"]
    audio["cuesheet"] = "FILE"
    audio["lyrics"] = LYRICS
    picture = Picture()
    picture.data, picture.mime, picture.type = b"jpeg", "image/jpeg", 3
    audio.add_picture(picture)
    audio.save()
    song.chmod(0o640)

    cut = await cut_file(song, 2000, 8000, 60)

    tags = FLAC(cut.path)
    tags.pop("encoder", None)  # ffmpeg wrote it into the song itself
    assert dict(tags) == {
        "title": ["Song"],
        "artist": ["One", "Two"],
        "lyrics": [MOVED],
    }
    assert [found.data for found in tags.pictures] == [b"jpeg"]
    assert cut.path.stat().st_mode & 0o777 == 0o640


async def test_mp3_tags(tmp_path: Path) -> None:
    song = make(tmp_path / "song.mp3", sound=10)
    tags = ID3()
    tags.add(TIT2(encoding=3, text="Song"))
    tags.add(TLEN(encoding=3, text="10000"))
    tags.add(CHAP(element_id="1", start_time=0, end_time=5000, sub_frames=[]))
    tags.add(TXXX(encoding=3, desc="iTunSMPB", text="0"))
    tags.add(TXXX(encoding=3, desc="MOOD", text="calm"))
    tags.add(APIC(encoding=3, mime="image/png", type=3, desc="", data=b"png"))
    tags.add(USLT(encoding=3, lang="eng", desc="", text=LYRICS))
    tags.add(
        SYLT(encoding=3, lang="eng", format=2, type=1, desc="",
             text=[("Gone", 500), ("Stays", 3000), ("Late", 9500)])
    )  # fmt: skip
    tags.save(song)

    found = ID3((await cut_file(song, 2000, 8000, 60)).path)

    assert found["TIT2"].text == ["Song"]
    assert found.getall("TLEN") == found.getall("CHAP") == []
    assert [frame.desc for frame in found.getall("TXXX")] == ["MOOD"]
    assert found.getall("APIC")[0].data == b"png"
    assert found.getall("USLT")[0].text == MOVED
    assert found.getall("SYLT")[0].text == [("Stays", 1000)]


async def test_m4a_tags(tmp_path: Path) -> None:
    song = make(tmp_path / "song.m4a", sound=10)
    audio = MP4(song)
    audio["\xa9nam"] = "Song"
    audio["trkn"] = [(3, 12)]
    audio["\xa9lyr"] = LYRICS
    audio["covr"] = [MP4Cover(b"\x89PNG", MP4Cover.FORMAT_PNG)]
    audio["----:com.example.player:iTunSMPB"] = MP4FreeForm(b"0")
    audio.save()

    tags = MP4((await cut_file(song, 2000, 8000, 60)).path).tags

    assert (tags["\xa9nam"], tags["trkn"]) == (["Song"], [(3, 12)])
    assert tags["\xa9lyr"] == [MOVED]
    assert bytes(tags["covr"][0]) == b"\x89PNG"
    assert not [name for name in tags if "iTunSMPB" in name]


async def test_what_cannot_be_cut_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    broken = tmp_path / "broken.flac"
    broken.write_bytes(b"not music")
    with pytest.raises(TrimError):
        await cut_file(broken, 0, 6000, 60)
    # an end the file does not have
    with pytest.raises(TrimError):
        await cut_file(make(tmp_path / "short.mp3"), 0, 20_000, 60)

    async def checksum(path: Path, *_: object) -> str:
        return path.name

    monkeypatch.setattr(cutter, "_checksum", checksum)
    with pytest.raises(TrimError, match="not the same"):
        await cut_file(make(tmp_path / "other.flac"), 0, 6000, 60)
    assert {file.name for file in tmp_path.iterdir()} == {
        "broken.flac",
        "short.mp3",
        "other.flac",
    }


def test_which_files_can_be_cut() -> None:
    assert can_cut("/music/a.FLAC")
    assert not can_cut("/music/a.wav")
    assert not can_cut(None)


def _silent(path: Path, seconds: int) -> Path:
    run = "ffmpeg -nostdin -v error -f lavfi -i anullsrc=r=8000:cl=mono -c:a flac"
    subprocess.run([*run.split(), "-t", str(seconds), str(path)], check=True)
    return path


async def test_a_recording_without_end_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    song = _silent(tmp_path / "a.flac", 100)
    assert (await read_waveform(song, 60)).duration_ms == 100_000
    monkeypatch.setattr("app.trim.cutter.LONGEST_SECONDS", 20)
    with pytest.raises(AudioAnalysisError, match="longer"):
        await read_waveform(song, 60)
