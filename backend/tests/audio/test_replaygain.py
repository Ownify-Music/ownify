"""Tests for ReplayGain 2.0 computation and tag writing (mutagen)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import mutagen
import pytest
from mutagen.flac import FLAC
from mutagen.id3 import ID3, ID3NoHeaderError
from mutagen.id3 import delete as delete_id3
from mutagen.mp4 import MP4

from app.audio.ebur128 import LoudnessMeasurement
from app.audio.replaygain import (
    _MP4_FREEFORM,
    AlbumGainValues,
    ReplayGainTagger,
    ReplayGainValues,
    _format_gain,
    _format_peak,
    _format_range,
    _format_reference,
    compute_gains,
    read_track_range,
)
from app.config import Settings

_RG_KEYS = [
    "REPLAYGAIN_TRACK_GAIN",
    "REPLAYGAIN_TRACK_PEAK",
    "REPLAYGAIN_ALBUM_GAIN",
    "REPLAYGAIN_ALBUM_PEAK",
    "REPLAYGAIN_TRACK_RANGE",
    "REPLAYGAIN_ALBUM_RANGE",
    "REPLAYGAIN_REFERENCE_LOUDNESS",
]


def _settings(write_tags: bool = True) -> Settings:
    return Settings(replaygain_write_tags=write_tags)


def _generate_sine(path: Path, frequency: int, duration: float, codec: str) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-nostats",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={frequency}:duration={duration}",
            "-c:a",
            codec,
            "-y",
            str(path),
        ],
        check=True,
        capture_output=True,
    )


@pytest.fixture()
def sine_flac(tmp_path: Path) -> Path:
    path = tmp_path / "sine.flac"
    _generate_sine(path, 440, 2.0, "flac")
    return path


@pytest.fixture()
def sine_mp3(tmp_path: Path) -> Path:
    path = tmp_path / "sine.mp3"
    _generate_sine(path, 440, 2.0, "libmp3lame")
    return path


def _values() -> ReplayGainValues:
    return ReplayGainValues(
        track_gain_db=-3.80,
        album_gain_db=-2.90,
        track_peak=0.988831,
        album_peak=1.0,
        track_range_lu=8.50,
        album_range_lu=11.20,
        reference_lufs=-18.0,
    )


# ─── Formatting helpers ──────────────────────────────────────────────────────


def test_format_gain() -> None:
    assert _format_gain(-3.80) == "-3.80 dB"
    assert _format_gain(2.5) == "2.50 dB"
    assert _format_gain(0.0) == "0.00 dB"


def test_format_peak() -> None:
    assert _format_peak(0.988831) == "0.988831"
    assert _format_peak(1.0) == "1.000000"


def test_format_range_and_reference() -> None:
    assert _format_range(8.5) == "8.50 LU"
    assert _format_reference(-18.0) == "-18.00 LUFS"


# ─── compute_gains pure math ─────────────────────────────────────────────────


def test_compute_gains_exact_values() -> None:
    track = LoudnessMeasurement(integrated_lufs=-14.20, true_peak_dbfs=-0.10, lra=8.50)
    album = LoudnessMeasurement(integrated_lufs=-15.10, true_peak_dbfs=0.0, lra=11.20)
    values = compute_gains(track, album, reference_lufs=-18.0)
    assert values.track_gain_db == pytest.approx(-3.80)
    assert values.album_gain_db == pytest.approx(-2.90)
    assert values.track_peak == pytest.approx(10 ** (-0.10 / 20))
    assert values.album_peak == pytest.approx(1.0)
    assert values.track_range_lu == pytest.approx(8.50)
    assert values.album_range_lu == pytest.approx(11.20)
    assert values.reference_lufs == pytest.approx(-18.0)


def test_compute_gains_rounding() -> None:
    track = LoudnessMeasurement(integrated_lufs=-14.234, true_peak_dbfs=-1.0, lra=8.456)
    values = compute_gains(track, track, reference_lufs=-18.0)
    assert values.track_gain_db == pytest.approx(-3.77)
    assert values.track_range_lu == pytest.approx(8.46)


# ─── FLAC writes ─────────────────────────────────────────────────────────────


def test_flac_write_exact_values_and_bit_perfect(sine_flac: Path) -> None:
    before_md5 = FLAC(str(sine_flac)).info.md5_signature
    tagger = ReplayGainTagger(_settings())
    tagger.write_tags(str(sine_flac), _values())

    audio = FLAC(str(sine_flac))
    assert audio.info.md5_signature == before_md5
    assert audio["REPLAYGAIN_TRACK_GAIN"] == ["-3.80 dB"]
    assert audio["REPLAYGAIN_TRACK_PEAK"] == ["0.988831"]
    assert audio["REPLAYGAIN_ALBUM_GAIN"] == ["-2.90 dB"]
    assert audio["REPLAYGAIN_ALBUM_PEAK"] == ["1.000000"]
    assert audio["REPLAYGAIN_TRACK_RANGE"] == ["8.50 LU"]
    assert audio["REPLAYGAIN_ALBUM_RANGE"] == ["11.20 LU"]
    assert audio["REPLAYGAIN_REFERENCE_LOUDNESS"] == ["-18.00 LUFS"]


def test_flac_idempotent_double_write(sine_flac: Path) -> None:
    tagger = ReplayGainTagger(_settings())
    tagger.write_tags(str(sine_flac), _values())
    tagger.write_tags(str(sine_flac), _values())

    audio = FLAC(str(sine_flac))
    rg_keys = [k.upper() for k in audio if k.upper().startswith("REPLAYGAIN_")]
    assert sorted(rg_keys) == sorted(_RG_KEYS)


# ─── MP3 writes ──────────────────────────────────────────────────────────────


def _mp3_rg_frames(path: Path) -> dict[str, str]:
    tags = ID3(str(path))
    return {
        f.desc: str(f.text[0])
        for f in tags.getall("TXXX")
        if f.desc.startswith("REPLAYGAIN_")
    }


def _decode_md5(path: Path) -> str:
    result = subprocess.run(
        [
            "ffmpeg",
            "-nostats",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(path),
            "-map",
            "0:a",
            "-f",
            "md5",
            "-",
        ],
        check=True,
        capture_output=True,
    )
    return result.stdout.decode().strip()


def test_mp3_write_exact_frames_and_idempotent(sine_mp3: Path) -> None:
    tagger = ReplayGainTagger(_settings())
    tagger.write_tags(str(sine_mp3), _values())

    frames = _mp3_rg_frames(sine_mp3)
    assert frames == {
        "REPLAYGAIN_TRACK_GAIN": "-3.80 dB",
        "REPLAYGAIN_TRACK_PEAK": "0.988831",
        "REPLAYGAIN_ALBUM_GAIN": "-2.90 dB",
        "REPLAYGAIN_ALBUM_PEAK": "1.000000",
        "REPLAYGAIN_TRACK_RANGE": "8.50 LU",
        "REPLAYGAIN_ALBUM_RANGE": "11.20 LU",
        "REPLAYGAIN_REFERENCE_LOUDNESS": "-18.00 LUFS",
    }

    tagger.write_tags(str(sine_mp3), _values())
    assert len(_mp3_rg_frames(sine_mp3)) == 7


def test_mp3_bit_perfect_after_tagging(sine_mp3: Path) -> None:
    before = _decode_md5(sine_mp3)
    ReplayGainTagger(_settings()).write_tags(str(sine_mp3), _values())
    assert _decode_md5(sine_mp3) == before


# ─── Non-taggable formats and the paranoia knob ──────────────────────────────


def test_non_taggable_extension_no_change(sine_flac: Path) -> None:
    wav = sine_flac.with_suffix(".wav")
    wav.write_bytes(sine_flac.read_bytes())
    before = wav.read_bytes()

    ReplayGainTagger(_settings()).write_tags(str(wav), _values())
    assert wav.read_bytes() == before


@pytest.mark.parametrize(
    ("name", "codec"), [("sine.opus", "libopus"), ("sine.ogg", "libvorbis")]
)
def test_ogg_files_get_vorbis_comments(tmp_path: Path, name: str, codec: str) -> None:
    path = tmp_path / name
    _generate_sine(path, 440, 2.0, codec)

    ReplayGainTagger(_settings()).write_tags(str(path), _values())
    ReplayGainTagger(_settings()).write_tags(str(path), _values())

    audio = mutagen.File(str(path))
    assert audio["REPLAYGAIN_TRACK_GAIN"] == ["-3.80 dB"]
    assert audio["REPLAYGAIN_ALBUM_RANGE"] == ["11.20 LU"]


def test_mp4_files_get_freeform_atoms(tmp_path: Path) -> None:
    path = tmp_path / "sine.m4a"
    _generate_sine(path, 440, 2.0, "aac")

    ReplayGainTagger(_settings()).write_tags(str(path), _values())
    ReplayGainTagger(_settings()).write_album_tags(
        str(path), AlbumGainValues(gain_db=-1.0, peak=0.5, range_lu=2.0)
    )

    tags = MP4(str(path)).tags
    key = _MP4_FREEFORM + "REPLAYGAIN_"
    assert [bytes(v) for v in tags[key + "TRACK_GAIN"]] == [b"-3.80 dB"]
    assert [bytes(v) for v in tags[key + "ALBUM_GAIN"]] == [b"-1.00 dB"]
    assert len([k for k in tags if k.startswith(key)]) == 7


@pytest.mark.parametrize(
    ("name", "codec"),
    [
        ("sine.flac", "flac"),
        ("sine.opus", "libopus"),
        ("sine.mp3", "libmp3lame"),
        ("sine.m4a", "aac"),
    ],
)
def test_the_range_is_read_back(tmp_path: Path, name: str, codec: str) -> None:
    path = tmp_path / name
    _generate_sine(path, 440, 2.0, codec)
    assert read_track_range(str(path)) is None

    ReplayGainTagger(_settings()).write_tags(str(path), _values())

    assert read_track_range(str(path)) == 8.5


def test_no_range_without_a_readable_file(tmp_path: Path) -> None:
    broken = tmp_path / "broken.flac"
    broken.write_bytes(b"no audio")
    assert read_track_range(str(broken)) is None
    assert read_track_range(str(tmp_path / "gone.mp3")) is None
    assert read_track_range(str(tmp_path / "a.wav")) is None


def test_write_tags_disabled_leaves_file_untouched(sine_flac: Path) -> None:
    before = sine_flac.read_bytes()
    ReplayGainTagger(_settings(write_tags=False)).write_tags(str(sine_flac), _values())
    assert sine_flac.read_bytes() == before


# ─── Missing album pass and album-only refresh ───────────────────────────────


def _track_only_values() -> ReplayGainValues:
    return ReplayGainValues(
        track_gain_db=-3.80,
        album_gain_db=None,
        track_peak=0.988831,
        album_peak=None,
        track_range_lu=8.50,
        album_range_lu=None,
        reference_lufs=-18.0,
    )


def test_compute_gains_without_album_leaves_album_fields_none() -> None:
    track = LoudnessMeasurement(integrated_lufs=-14.20, true_peak_dbfs=-0.10, lra=8.50)
    values = compute_gains(track, None, reference_lufs=-18.0)
    assert values.track_gain_db == pytest.approx(-3.80)
    assert values.album_gain_db is None
    assert values.album_peak is None
    assert values.album_range_lu is None


def test_flac_write_without_album_drops_stale_album_tags(sine_flac: Path) -> None:
    tagger = ReplayGainTagger(_settings())
    tagger.write_tags(str(sine_flac), _values())
    tagger.write_tags(str(sine_flac), _track_only_values())

    audio = FLAC(str(sine_flac))
    rg_keys = sorted(k.upper() for k in audio if k.upper().startswith("REPLAYGAIN_"))
    assert rg_keys == sorted(k for k in _RG_KEYS if "_ALBUM_" not in k)
    assert audio["REPLAYGAIN_TRACK_GAIN"] == ["-3.80 dB"]


def test_flac_write_album_tags_keeps_track_tags(sine_flac: Path) -> None:
    tagger = ReplayGainTagger(_settings())
    tagger.write_tags(str(sine_flac), _track_only_values())
    tagger.write_album_tags(
        str(sine_flac), AlbumGainValues(gain_db=-1.5, peak=0.5, range_lu=9.0)
    )

    audio = FLAC(str(sine_flac))
    assert audio["REPLAYGAIN_TRACK_GAIN"] == ["-3.80 dB"]
    assert audio["REPLAYGAIN_TRACK_RANGE"] == ["8.50 LU"]
    assert audio["REPLAYGAIN_ALBUM_GAIN"] == ["-1.50 dB"]
    assert audio["REPLAYGAIN_ALBUM_PEAK"] == ["0.500000"]
    assert audio["REPLAYGAIN_ALBUM_RANGE"] == ["9.00 LU"]
    assert audio["REPLAYGAIN_REFERENCE_LOUDNESS"] == ["-18.00 LUFS"]


def test_mp3_write_album_tags_replaces_only_album_frames(sine_mp3: Path) -> None:
    tagger = ReplayGainTagger(_settings())
    tagger.write_tags(str(sine_mp3), _values())
    tagger.write_album_tags(
        str(sine_mp3), AlbumGainValues(gain_db=-1.5, peak=0.5, range_lu=9.0)
    )

    frames = _mp3_rg_frames(sine_mp3)
    assert len(frames) == 7
    assert frames["REPLAYGAIN_TRACK_GAIN"] == "-3.80 dB"
    assert frames["REPLAYGAIN_ALBUM_GAIN"] == "-1.50 dB"
    assert frames["REPLAYGAIN_ALBUM_PEAK"] == "0.500000"
    assert frames["REPLAYGAIN_ALBUM_RANGE"] == "9.00 LU"


def test_write_album_tags_disabled_leaves_file_untouched(sine_flac: Path) -> None:
    before = sine_flac.read_bytes()
    ReplayGainTagger(_settings(write_tags=False)).write_album_tags(
        str(sine_flac), AlbumGainValues(gain_db=-1.5, peak=0.5, range_lu=9.0)
    )
    assert sine_flac.read_bytes() == before


# ─── MP3 without any ID3 header ──────────────────────────────────────────────


@pytest.fixture()
def untagged_mp3(sine_mp3: Path) -> Path:
    delete_id3(str(sine_mp3))
    with pytest.raises(ID3NoHeaderError):
        ID3(str(sine_mp3))
    return sine_mp3


def test_mp3_without_id3_header_gets_tagged(untagged_mp3: Path) -> None:
    before = _decode_md5(untagged_mp3)
    tagger = ReplayGainTagger(_settings())

    tagger.write_tags(str(untagged_mp3), _values())

    assert _mp3_rg_frames(untagged_mp3)["REPLAYGAIN_TRACK_GAIN"] == "-3.80 dB"
    assert len(_mp3_rg_frames(untagged_mp3)) == 7
    assert ID3(str(untagged_mp3)).version[:2] == (2, 4)
    assert _decode_md5(untagged_mp3) == before

    tagger.write_tags(str(untagged_mp3), _values())
    assert len(_mp3_rg_frames(untagged_mp3)) == 7


def test_mp3_without_id3_header_album_only_write(untagged_mp3: Path) -> None:
    ReplayGainTagger(_settings()).write_album_tags(
        str(untagged_mp3), AlbumGainValues(gain_db=-1.5, peak=0.5, range_lu=9.0)
    )

    assert _mp3_rg_frames(untagged_mp3) == {
        "REPLAYGAIN_ALBUM_GAIN": "-1.50 dB",
        "REPLAYGAIN_ALBUM_PEAK": "0.500000",
        "REPLAYGAIN_ALBUM_RANGE": "9.00 LU",
    }
