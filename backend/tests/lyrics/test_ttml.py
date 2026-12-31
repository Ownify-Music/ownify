"""TTML lyrics: written, read back, corrected and cut."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from app.lyrics.lyrics_editor import LyricsEditError, replace_line
from app.lyrics.lyrics_reader import read_lyrics, read_lyrics_preview
from app.lyrics.ttml import (
    is_ttml,
    parse_ttml,
    replace_ttml_line,
    serialize_ttml,
    shift_ttml,
)
from app.lyrics.word_lines import Word, WordLine

LINES = [
    WordLine(
        1000,
        "All night",
        (Word(1000, 1400, "All "), Word(1500, 2000, "night")),
        translation="Всю ночь",
    ),
    WordLine(2500, ""),
    WordLine(3000, "愛 & <3", translation="любовь", reading="ai"),
]
WRITTEN = """\
<?xml version="1.0" encoding="UTF-8"?>
<tt xmlns="http://www.w3.org/ns/ttml" xmlns:itunes="http://music.apple.com/lyric-ttml-internal" itunes:timing="Word" xml:lang="en">
  <head>
    <metadata>
      <iTunesMetadata xmlns="http://music.apple.com/lyric-ttml-internal">
        <translations>
          <translation xml:lang="ru" type="subtitle">
            <text for="L1">Всю ночь</text>
            <text for="L3">любовь</text>
          </translation>
        </translations>
        <transliterations>
          <transliteration xml:lang="zh-Latn">
            <text for="L3">ai</text>
          </transliteration>
        </transliterations>
      </iTunesMetadata>
    </metadata>
  </head>
  <body dur="00:08.000">
    <div>
      <p begin="00:01.000" end="00:02.000" itunes:key="L1"><span begin="00:01.000" end="00:01.400">All</span> <span begin="00:01.500" end="00:02.000">night</span></p>
      <p begin="00:02.500" end="00:03.000" itunes:key="L2"></p>
      <p begin="00:03.000" end="00:08.000" itunes:key="L3">愛 &amp; &lt;3</p>
    </div>
  </body>
</tt>
"""  # noqa: E501
FOREIGN = """\
<tt xmlns="http://www.w3.org/ns/ttml" xmlns:ttm="http://www.w3.org/ns/ttml#metadata">
<head><metadata><ttm:agent type="person" xml:id="v1"/></metadata></head>
<body><div>
  <p begin="1.5s" dur="2s" ttm:agent="v1"><span begin="1.5s" end="2s">He</span><span
    begin="2s" end="2500ms">llo</span> <span ttm:role="x-bg"><span begin="3s"
    end="3.5s">(oh)</span></span><span ttm:role="x-translation">Привет</span></p>
  <p begin="0:01:02.25" end="1:04">Bye<br/>now</p>
</div></body></tt>"""


def _written(**values: object) -> str:
    values = {"language": "en", "translation_language": "ru", **values}
    return serialize_ttml(LINES, **values)  # type: ignore[arg-type]


def test_what_players_read() -> None:
    text = _written()
    assert text == WRITTEN
    assert is_ttml(text) and not is_ttml("[00:01.00] <tt>") and not is_ttml("a")
    found = parse_ttml(text)
    assert (found.language, found.translation_language) == ("en", "ru")
    assert found.places == [0, 1, 2]
    assert found.timed and found.bilingual and found.has_words
    for line, read in zip(LINES, found.lines, strict=True):
        assert (read.time_ms, read.text, read.words) == (
            line.time_ms, line.text, line.words,
        )  # fmt: skip
        assert (read.translation, read.reading) == (line.translation, line.reading)


def test_the_last_line_lasts_as_long_as_the_song() -> None:
    text = _written(length_ms=3_725_250)
    assert 'begin="00:03.000" end="01:02:05.250"' in text
    assert 'dur="01:02:05.250"' in text


def test_nothing_known_and_nothing_valid() -> None:
    lines = [WordLine(0, "a\x00b", (Word(500, 400, "a\x00b"),), translation="c")]
    text = serialize_ttml(lines, language="No Such <", translation_language=None)
    ET.fromstring(text)
    assert 'xml:lang="und"' in text and "No Such" not in text
    assert parse_ttml(text).lines[0].words == (Word(500, 500, "ab"),)


def test_files_from_elsewhere() -> None:
    [first, second] = parse_ttml(FOREIGN).lines
    assert (first.time_ms, first.end_ms, first.text) == (1500, 3500, "Hello (oh)")
    assert first.words == (
        Word(1500, 2000, "He"),
        Word(2000, 2500, "llo "),
        Word(3000, 3500, "(oh)"),
    )
    assert first.translation == "Привет"
    assert (second.time_ms, second.end_ms, second.text) == (62_250, 64_000, "Bye now")


@pytest.mark.parametrize(
    "text",
    [
        "<tt",
        "<html></html>",
        '<!DOCTYPE tt [<!ENTITY a "b">]><tt xmlns="http://www.w3.org/ns/ttml"/>',
    ],
)
def test_what_is_not_ttml(text: str) -> None:
    with pytest.raises(ValueError):
        parse_ttml(text)


def test_a_file_is_read_like_any_other(tmp_path: Path) -> None:
    path = tmp_path / "a.ttml"
    path.write_text(_written(), encoding="utf-8")
    found = read_lyrics(str(path), tmp_path)
    assert found is not None
    assert (found.kind, found.bilingual, found.editable) == ("synced", True, True)
    assert found.lines == [
        (1000, "All night", "Всю ночь", 0),
        (2500, "", None, 1),
        (3000, "愛 & <3 (ai)", "любовь", 2),
    ]
    text, _ = read_lyrics_preview(str(path), 5) or ("", False)
    assert text.splitlines()[0] == "[00:01.00] All night / Всю ночь"
    path.write_text("<tt broken", encoding="utf-8")
    assert read_lyrics(str(path), tmp_path) is None


# ─── Changing ─────────────────────────────────────────────────────────────────


def test_a_corrected_line_keeps_the_times_of_its_words() -> None:
    changed = replace_line(_written(), 0, "All light", "Весь свет")
    first, _, last = parse_ttml(changed).lines
    assert first.words == (Word(1000, 1400, "All "), Word(1500, 2000, "light"))
    assert first.translation == "Весь свет"
    assert (last.text, last.translation, last.reading) == ("愛 & <3", "любовь", "ai")
    # players find the blocks by their names
    assert '<iTunesMetadata xmlns="http://music.apple.com' in changed
    assert "<translation " in changed and "itunes:key" in changed
    # only the translation: the line itself is not touched
    changed = replace_line(_written(), 0, "All night", "Ночь")
    assert changed.count("<span") == 2
    assert parse_ttml(changed).lines[0].translation == "Ночь"


def test_readings_and_translations_come_and_go() -> None:
    text = replace_line(_written(), 2, "夢 (yume)", "")
    line = parse_ttml(text).lines[2]
    assert (line.text, line.reading, line.translation) == ("夢", "yume", None)
    text = replace_line(text, 2, "夢", "сон")
    line = parse_ttml(text).lines[2]
    assert (line.text, line.reading, line.translation) == ("夢", None, "сон")


@pytest.mark.parametrize(("place", "text"), [(9, "x"), (-1, "x"), (0, " ")])
def test_a_line_that_cannot_be_corrected(place: int, text: str) -> None:
    with pytest.raises(LyricsEditError):
        replace_line(_written(), place, text, "x")


def test_what_only_a_foreign_file_has_stays() -> None:
    changed = replace_ttml_line(FOREIGN, 1, "Bye", "Пока")
    assert 'agent type="person"' in changed.replace("ttm:", "")
    assert [line.translation for line in parse_ttml(changed).lines] == [
        "Привет",
        "Пока",
    ]


def test_a_cut_moves_every_time() -> None:
    moved = parse_ttml(shift_ttml(_written(), 1200, 60_000))
    assert [line.time_ms for line in moved.lines] == [0, 1300, 1800]
    assert moved.lines[0].words == (Word(0, 200, "All "), Word(300, 800, "night"))
    assert moved.lines[2].translation == "любовь"
    # a line that is not heard any more takes its translation along
    text = shift_ttml(_written(), 2900, 60_000)
    assert [line.text for line in parse_ttml(text).lines] == ["", "愛 & <3"]
    assert "Всю ночь" not in text and 'dur="01:00.000"' in text
    assert parse_ttml(shift_ttml(_written(), 0, 2000)).lines[-1].text == "All night"
    # and back
    back = parse_ttml(shift_ttml(shift_ttml(_written(), 500, None), -500, None))
    assert [line.time_ms for line in back.lines] == [1000, 2500, 3000]
