"""The format of word lyrics, and how they follow the lyrics file."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from app.library.audio_files import instrumental_of, is_instrumental
from app.lyrics.lyrics_files import as_text
from app.lyrics.track_files import adopt_existing_lyrics, store_lyrics
from app.lyrics.word_files import (
    follow_lyrics,
    from_lrc,
    gather,
    read_words,
    remove_words,
    store_words,
)
from app.lyrics.word_lines import Word, WordLine, pieces_of
from app.lyrics.word_lyrics import lines_only, parse_words, serialize_words

SUNG = [
    WordLine(1000, "All night", (Word(1000, 1400, "All "), Word(1500, 2000, "night"))),
    WordLine(3000, "Long gone", (Word(3100, 3500, "Long "), Word(3500, 4200, "gone"))),
]


@pytest.fixture
def song(tmp_path: Path) -> Path:
    path = tmp_path / "01. A.B. Song.flac"
    path.write_bytes(b"music")
    return path


def _words(song: Path) -> str:
    """The word times beside a song, whichever file has them."""
    return serialize_words(read_words(song) or [])


def _before(song: Path) -> None:
    """The word times in a file of their own, as it was once."""
    song.with_suffix(".elrc").write_text(serialize_words(SUNG), encoding="utf-8")


def _lrc(song: Path, *texts: str) -> None:
    lines = "".join(
        f"[00:0{at}.00] {text}\n" for at, text in zip((1, 3), texts, strict=True)
    )
    song.with_suffix(".lrc").write_text(lines, encoding="utf-8")


# ─── The format ───────────────────────────────────────────────────────────────


def test_what_players_read() -> None:
    second = [
        SUNG[0],
        WordLine(3000, "Long gone", SUNG[1].words, translation="Давно ушла"),
    ]
    text = serialize_words(second)
    assert text == (
        "[00:01.00]<00:01.00>All <00:01.50>night<00:02.00>\n"
        "[00:03.00]<00:03.10>Long <00:03.50>gone<00:04.20>\n"
        "[00:03.00]Давно ушла\n"
    )
    read = parse_words(text)
    assert [(line.text, line.second) for line in read] == [
        ("All night", None),
        ("Long gone", "Давно ушла"),
    ]
    # the end of a word is the beginning of the next one
    assert read[0].words == (Word(1000, 1500, "All "), Word(1500, 2000, "night"))
    assert serialize_words(read) == text
    assert lines_only(read) == (
        "[00:01.00] All night\n[00:03.00] Long gone / Давно ушла\n"
    )


def test_times_never_go_backwards() -> None:
    words = (Word(800, 900, "a "), Word(700, 750, "b"))
    assert serialize_words([WordLine(1000, "a b", words)]) == (
        "[00:01.00]<00:01.00>a <00:01.00>b<00:01.00>\n"
    )


def test_files_from_elsewhere() -> None:
    read = parse_words(
        "\ufeff[ti:Song]\r\n"
        "[00:01.00] <00:01.00>One <00:01.50> <00:02.00>two\r\n"
        "[00:02.50]\r\n"
        "[00:05.00]only a line\r\n"
        "not a line\r\n"
        "[00:05.00]its translation\r\n"
        "[00:09.00]<00:09.00>last"
    )
    assert [line.text for line in read] == ["One two", "", "only a line", "last"]
    assert read[0].words == (Word(1000, 1500, "One "), Word(2000, 2500, "two"))
    assert read[2].second == "its translation"
    assert read[3].words == (Word(9000, 10000, "last"),)


@pytest.mark.parametrize(
    ("text", "pieces"),
    [
        ("All  night long", ["All ", "night ", "long"]),
        ("君が好きだよ、ねえ baby", [*"君が好きだ", "よ、", "ね", "え ", "baby"]),
        ("ちょっとラーメン", ["ちょ", "っ", "と", "ラー", "メ", "ン"]),
        ("사랑 해요", ["사랑 ", "해요"]),
        ("ไม่เป็นไร", ["ไม่", "เป็", "น", "ไร"]),
        ("", []),
    ],
)
def test_what_is_lit_up_at_once(text: str, pieces: list[str]) -> None:
    assert pieces_of(text) == pieces


# ─── Following the lyrics file ────────────────────────────────────────────────


def test_a_translation_stands_under_the_words(song: Path) -> None:
    _lrc(song, "All night / Всю ночь", "Long gone / Давно ушла")
    assert store_words(song, SUNG) == song.with_suffix(".ttml")
    assert "[00:01.00]Всю ночь\n" in _words(song)
    # one file has it all
    assert {path.suffix for path in song.parent.iterdir()} == {".flac", ".ttml"}


def test_words_in_a_file_of_their_own_follow(song: Path) -> None:
    _before(song)
    _lrc(song, "All night / Ночь", "Long gone / Нет её")
    follow_lyrics(song)
    assert "[00:01.00]Ночь\n" in _words(song)
    # no translation any more
    _lrc(song, "All night", "Long gone")
    follow_lyrics(song.with_suffix(".lrc"))
    assert _words(song) == serialize_words(SUNG)


def test_only_a_translation_in_the_file(song: Path) -> None:
    _lrc(song, "Всю ночь", "Давно ушла")
    # the original is sung, the file's text stands under it
    assert store_words(song, SUNG)
    assert [line.second for line in read_words(song) or []] == [
        "Всю ночь",
        "Давно ушла",
    ]


def test_a_reading_stands_under_the_signs(song: Path) -> None:
    line = WordLine(1000, "愛", (Word(1000, 2000, "愛"),))
    other = WordLine(3000, "夢", (Word(3000, 4000, "夢"),))
    _lrc(song, "愛 (ai) / любовь", "夢 (yume) / сон")
    assert store_words(song, [line, other])
    assert [found.second for found in read_words(song) or []] == [
        "ai / любовь",
        "yume / сон",
    ]


def test_a_corrected_line_keeps_its_times(song: Path) -> None:
    _before(song)
    _lrc(song, "All light", "Long gone")
    follow_lyrics(song)
    assert "<00:01.00>All <00:01.50>light<00:02.00>" in _words(song)
    # another number of words: spread by their length
    _lrc(song, "All light", "So long, gone")
    follow_lyrics(song)
    assert "<00:03.10>So <00:03.30>long, <00:03.80>gone<00:04.20>" in _words(song)


def test_other_lyrics_take_the_words_away(song: Path) -> None:
    _before(song)
    _lrc(song, "Something / Что-то", "Else here / Иное")
    follow_lyrics(song)
    assert not song.with_suffix(".elrc").exists()


def test_a_line_without_words_and_a_gap_stay(song: Path) -> None:
    song.with_suffix(".lrc").write_text(
        "[00:01.00] All night\n[00:02.10]\n[00:03.00] Long gone\n[00:07.00] (Oh)\n",
        encoding="utf-8",
    )
    assert store_words(song, SUNG)
    assert _words(song).splitlines()[1] == "[00:02.10]"
    assert _words(song).splitlines()[3] == "[00:07.00](Oh)"


def test_plain_lyrics_are_matched_by_their_text(song: Path) -> None:
    song.with_suffix(".txt").write_text(
        "[Chorus]\n\nAll night / Всю ночь\nLong gone / Давно ушла\n", encoding="utf-8"
    )
    assert store_words(song, SUNG)
    assert [line.second for line in read_words(song) or []] == [
        "Всю ночь",
        "Давно ушла",
    ]


def test_a_plain_line_nobody_sang_in_time_stays(song: Path) -> None:
    song.with_suffix(".txt").write_text(
        "Intro talk\nAll night\nHey\nLong gone\nOh\n", encoding="utf-8"
    )
    assert store_words(song, SUNG)
    lines = read_words(song) or []
    assert [(line.time_ms, line.text) for line in lines] == [
        (0, "Intro talk"),
        (1000, "All night"),
        (2000, "Hey"),
        (3000, "Long gone"),
        (4200, "Oh"),
    ]


def test_no_lyrics_file_no_words(song: Path) -> None:
    assert not store_words(song, SUNG)
    _before(song)
    follow_lyrics(song)
    assert not song.with_suffix(".elrc").exists()


def test_words_that_came_alone_get_a_lyrics_file(song: Path) -> None:
    _before(song)
    path = song.with_suffix(".ttml")
    assert adopt_existing_lyrics(str(song)) == (str(path), "synced")
    assert not song.with_suffix(".elrc").exists()
    assert _words(song) == serialize_words(SUNG)
    assert adopt_existing_lyrics(str(song)) == (str(path), "synced")


def test_words_go_and_the_lyrics_stay(song: Path) -> None:
    _lrc(song, "All night / Всю ночь", "Long gone / Давно ушла")
    store_words(song, SUNG)
    remove_words(song)
    assert read_words(song) is None
    shown = as_text(song.with_suffix(".ttml").read_text(encoding="utf-8"))
    assert (
        shown == "[00:01.00] All night / Всю ночь\n[00:03.00] Long gone / Давно ушла\n"
    )


# ─── What was there before ────────────────────────────────────────────────────


def _parts(lines: list[WordLine]) -> list[tuple[str, str | None, str | None]]:
    return [(line.text, line.reading, line.translation) for line in lines]


def test_every_way_an_lrc_is_written() -> None:
    behind = from_lrc("[00:01.00] 愛 (ai) / любовь\n[00:02.00] Baby / Детка\n")
    under = from_lrc(
        "[00:01.00]愛\n[00:01.00]ai / любовь\n[00:02.00]Baby\n[00:02.00]Детка\n"
    )
    assert _parts(behind) == _parts(under)
    assert _parts(under) == [("愛", "ai", "любовь"), ("Baby", None, "Детка")]
    # a reading alone is no translation, and English is one
    read = from_lrc("[00:01.00]さようなら\n[00:01.00]sayonara\n")
    assert _parts(read) == [("さようなら", "sayonara", None)]
    told = from_lrc("[00:01.00]さようなら\n[00:01.00]Farewell, friend\n")
    assert _parts(told) == [("さようなら", None, "Farewell, friend")]
    # one language: brackets and slashes are a part of the song
    alone = from_lrc("[00:01.00] AC / DC\n[00:02.00] Oh (oh)\n[00:03.00] La\n")
    assert _parts(alone)[:2] == [("AC / DC", None, None), ("Oh (oh)", None, None)]
    assert from_lrc("no time\n") == []


def test_repeated_lines_and_an_offset() -> None:
    lines = from_lrc("[offset:+500]\n[00:05.00][00:01.00] One\n[00:03.00] Two\n")
    assert [(line.time_ms, line.text) for line in lines] == [
        (500, "One"),
        (2500, "Two"),
        (4500, "One"),
    ]


async def test_an_offset_of_the_provider_counts(song: Path) -> None:
    text = "[offset:500]\n[00:01.00] One\n[00:02.00] Two"
    stored = await store_lyrics(None, song, "synced", text)
    assert stored == (str(song.with_suffix(".ttml")), "synced")
    shown = as_text(song.with_suffix(".ttml").read_text(encoding="utf-8"))
    assert shown == "[00:00.50] One\n[00:01.50] Two\n"


def test_the_words_of_the_file_beside_are_gathered(song: Path) -> None:
    _before(song)
    _lrc(song, "All night / Всю ночь", "Long gone / Давно ушла")
    lines = gather(song) or []
    assert [line.translation for line in lines] == ["Всю ночь", "Давно ушла"]
    assert all(line.words for line in lines)
    # words of another song are left out
    _lrc(song, "Something / Что-то", "Else here / Иное")
    assert not any(line.words for line in gather(song) or [])


# ─── Beside the instrumental ──────────────────────────────────────────────────


def test_an_instrumental_has_the_lyrics_of_its_track(song: Path) -> None:
    copy = instrumental_of(song)
    assert copy.name == "01. A.B. Song [Instrumental].flac"
    copy.write_bytes(b"no voice")
    assert is_instrumental(copy) and not is_instrumental(song)
    copy.with_suffix(".txt").write_text("old", encoding="utf-8")
    _lrc(song, "All night", "Long gone")
    store_words(song, SUNG)
    beside = {path.suffix for path in song.parent.glob("*[[]Instrumental].*")}
    assert beside == {".flac", ".ttml"}
    assert _words(copy) == _words(song)
    # alone it is a track like any other
    song.unlink()
    assert not is_instrumental(copy)


def test_many_lines_at_one_time_take_no_time() -> None:
    document = "[00:01.00] <00:01.00> a\n" * 20_000 + "[00:03.00] <00:03.00> b\n"
    started = time.monotonic()
    lines = parse_words(document)
    assert time.monotonic() - started < 3
    assert len(lines) == 20_001
    assert lines[0].words[0].end_ms <= 3000
