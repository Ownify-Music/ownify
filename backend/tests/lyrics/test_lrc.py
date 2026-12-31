"""Unit tests for the LRC parser, serializer, validator and fuzzy-pairing helpers."""

from __future__ import annotations

import logging

import pytest

from app.lyrics.lrc import (
    LrcLine,
    extract_timecodes,
    parse_lrc,
    serialize_lrc,
    strip_timecodes_to_numbered,
    zip_timecodes_with_text_detailed,
)

_SAMPLE_LRC = (
    "[ti:Airbag]\n"
    "[ar:Radiohead]\n"
    "[al:OK Computer]\n"
    "[by:Ownify]\n"
    "[offset:+500]\n"
    "\n"
    "[00:00.00]\n"
    "[00:12.34]In an interstellar burst\n"
    "[00:45.00][01:20.50]I am back to save the universe\n"
)

_SAMPLE_PARSED = [
    LrcLine(time_ms=0, text=""),
    LrcLine(time_ms=12_340, text="In an interstellar burst"),
    LrcLine(time_ms=45_000, text="I am back to save the universe"),
    LrcLine(time_ms=80_500, text="I am back to save the universe"),
]

_FUZZY_LRC = (
    "[ti:Airbag]\n"
    "[ar:Radiohead]\n"
    "[00:00.00]\n"
    "[00:12.34]In an interstellar burst\n"
    "[00:45.00]I am back to save the universe\n"
)

_FUZZY_TIMECODES = [0, 12_340, 45_000]
_FUZZY_ORIGINAL = ["", "In an interstellar burst", "I am back to save the universe"]


def test_parse_valid_lrc() -> None:
    assert parse_lrc(_SAMPLE_LRC) == _SAMPLE_PARSED


def test_parse_sorts_unsorted_lines() -> None:
    raw = "[01:00.00]later\n[00:05.00]earlier\n[00:30.00]middle\n"
    assert parse_lrc(raw) == [
        LrcLine(time_ms=5_000, text="earlier"),
        LrcLine(time_ms=30_000, text="middle"),
        LrcLine(time_ms=60_000, text="later"),
    ]


def test_parse_splits_multi_timestamp_lines() -> None:
    parsed = parse_lrc("[00:45.00][01:20.50]Chorus\n")
    assert parsed == [
        LrcLine(time_ms=45_000, text="Chorus"),
        LrcLine(time_ms=80_500, text="Chorus"),
    ]


def test_parse_strips_metadata_headers() -> None:
    raw = (
        "[ti:T]\n[ar:A]\n[al:B]\n[by:X]\n[offset:+500]\n[re:Z]\n[ve:1]\n"
        "[00:01.00]line\n"
    )
    assert parse_lrc(raw) == [LrcLine(time_ms=1_000, text="line")]


def test_parse_preserves_empty_text_lines() -> None:
    assert parse_lrc("[00:00.00]\n[00:05.00]\n") == [
        LrcLine(time_ms=0, text=""),
        LrcLine(time_ms=5_000, text=""),
    ]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("[00:12]beat", [LrcLine(time_ms=12_000, text="beat")]),
        ("[0:12.5]beat", [LrcLine(time_ms=12_500, text="beat")]),
        ("[00:12.34]beat", [LrcLine(time_ms=12_340, text="beat")]),
        ("[00:12.345]beat", [LrcLine(time_ms=12_345, text="beat")]),
        ("[00:12:34]beat", [LrcLine(time_ms=12_340, text="beat")]),
    ],
)
def test_parse_timestamp_variants(raw: str, expected: list[LrcLine]) -> None:
    assert parse_lrc(raw) == expected


def test_parse_drops_blank_and_malformed_lines() -> None:
    raw = "\n   \nno timestamp here\nrandom text [00:12.00]\n[00:07.00]kept\n"
    assert parse_lrc(raw) == [LrcLine(time_ms=7_000, text="kept")]


def test_serialize_canonical_form() -> None:
    serialized = serialize_lrc(_SAMPLE_PARSED, {})
    assert serialized == (
        "[00:00.00]\n"
        "[00:12.34] In an interstellar burst\n"
        "[00:45.00] I am back to save the universe\n"
        "[01:20.50] I am back to save the universe\n"
    )


def test_serialize_prepends_metadata_headers() -> None:
    serialized = serialize_lrc(
        [LrcLine(time_ms=1_000, text="line")],
        {"ti": "T", "ar": "A", "al": "B", "by": "Ownify translated by gpt-4o-mini"},
    )
    assert serialized == (
        "[ti:T]\n"
        "[ar:A]\n"
        "[al:B]\n"
        "[by:Ownify translated by gpt-4o-mini]\n"
        "[00:01.00] line\n"
    )


def test_serialize_sub_centisecond_precision() -> None:
    serialized = serialize_lrc([LrcLine(time_ms=12_345, text="x")], {})
    assert serialized == "[00:12.345] x\n"


def test_serialize_empty_input_returns_empty_string() -> None:
    assert serialize_lrc([], {}) == ""
    assert serialize_lrc([], None) == ""


def test_round_trip_preserves_parsed_lines() -> None:
    assert parse_lrc(serialize_lrc(parse_lrc(_SAMPLE_LRC), {})) == parse_lrc(
        _SAMPLE_LRC
    )


def test_extract_timecodes_returns_ordered_sequence() -> None:
    assert extract_timecodes(_SAMPLE_LRC) == [0, 12_340, 45_000, 80_500]


def test_extract_timecodes_includes_instrumental_lines() -> None:
    assert extract_timecodes("[00:00.00]\n[00:05.00]\n") == [0, 5_000]


def test_extract_timecodes_splits_multi_timestamp_lines() -> None:
    assert extract_timecodes("[00:45.00][01:20.50]Chorus\n") == [45_000, 80_500]


def test_extract_timecodes_ignores_metadata_and_malformed_lines() -> None:
    raw = "[ti:T]\n[ar:A]\n\n   \nno timestamp here\n[00:07.00]kept\n"
    assert extract_timecodes(raw) == [7_000]


def test_extract_timecodes_empty_document() -> None:
    assert extract_timecodes("") == []


def test_strip_timecodes_returns_text_only_lines() -> None:
    assert strip_timecodes_to_numbered(_SAMPLE_LRC) == [
        "",
        "In an interstellar burst",
        "I am back to save the universe",
        "I am back to save the universe",
    ]


def test_strip_and_extract_are_index_aligned() -> None:
    raw = "[00:03.00]a\n[00:04.00]\n[00:05.00]c\n"
    stripped = strip_timecodes_to_numbered(raw)
    assert stripped == ["a", "", "c"]
    assert len(stripped) == len(extract_timecodes(raw))


def test_zip_equal_counts_pairs_one_to_one() -> None:
    translated = ["", "Межзвёздный взрыв", "Я вернусь спасти вселенную"]
    result = _zip(_FUZZY_TIMECODES, translated, _FUZZY_ORIGINAL, {"ti": "Airbag"})
    assert result == (
        "[ti:Airbag]\n"
        "[00:00.00]\n"
        "[00:12.34] Межзвёздный взрыв\n"
        "[00:45.00] Я вернусь спасти вселенную\n"
    )


def test_zip_fewer_translated_backfills_original(
    caplog: pytest.LogCaptureFixture,
) -> None:
    translated = ["", "Межзвёздный взрыв"]
    with caplog.at_level(logging.WARNING, logger="app.lyrics.lrc"):
        result = _zip(_FUZZY_TIMECODES, translated, _FUZZY_ORIGINAL, {})
    assert result == (
        "[00:00.00]\n"
        "[00:12.34] Межзвёздный взрыв\n"
        "[00:45.00] I am back to save the universe\n"
    )
    assert any("dropped 1 lines" in record.getMessage() for record in caplog.records)


def test_zip_more_translated_truncates_extras(
    caplog: pytest.LogCaptureFixture,
) -> None:
    timecodes = [0, 12_340]
    originals = ["", "In an interstellar burst"]
    translated = ["", "Межзвёздный взрыв", "лишняя строка", "ещё одна лишняя"]
    with caplog.at_level(logging.WARNING, logger="app.lyrics.lrc"):
        result = _zip(timecodes, translated, originals, {})
    assert result == "[00:00.00]\n[00:12.34] Межзвёздный взрыв\n"
    assert any("2 extra lines" in record.getMessage() for record in caplog.records)


@pytest.mark.parametrize("blank", ["", "   "])
def test_zip_blanked_non_empty_line_restores_original(
    blank: str, caplog: pytest.LogCaptureFixture
) -> None:
    translated = ["", blank, "Я вернусь спасти вселенную"]
    with caplog.at_level(logging.WARNING, logger="app.lyrics.lrc"):
        result = _zip(_FUZZY_TIMECODES, translated, _FUZZY_ORIGINAL, {})
    assert result == (
        "[00:00.00]\n"
        "[00:12.34] In an interstellar burst\n"
        "[00:45.00] Я вернусь спасти вселенную\n"
    )
    assert any(
        "blanked 1 non-empty" in record.getMessage() for record in caplog.records
    )


def test_zip_preserves_instrumental_empty_lines() -> None:
    result = _zip([0, 5_000], ["", ""], ["", ""], {})
    assert result == "[00:00.00]\n[00:05.00]\n"


def test_zip_handles_multi_timestamp_input() -> None:
    raw = "[00:45.00][01:20.50]Chorus\n"
    result = _zip(
        extract_timecodes(raw),
        ["Припев", "Припев (повтор)"],
        strip_timecodes_to_numbered(raw),
        {},
    )
    assert result == "[00:45.00] Припев\n[01:20.50] Припев (повтор)\n"


def test_zip_round_trip_consistency() -> None:
    timecodes = extract_timecodes(_FUZZY_LRC)
    originals = strip_timecodes_to_numbered(_FUZZY_LRC)
    translated = ["", "Межзвёздный взрыв", "Я вернусь спасти вселенную"]
    result = _zip(timecodes, translated, originals, {"ti": "Airbag", "ar": "Radiohead"})
    assert all(line.startswith("[") for line in result.splitlines() if line)
    parsed = parse_lrc(result)
    assert [line.time_ms for line in parsed] == timecodes
    assert [line.text for line in parsed] == translated


def test_zip_degrades_gracefully_on_any_mismatch() -> None:
    assert _zip([], [], [], {}) == ""
    assert _zip([], [], ["orphan"], {}) == ""
    assert _zip([1_000], [], ["original"], {}) == "[00:01.00] original\n"
    assert _zip([1_000], ["translated"], [], {}) == "[00:01.00] translated\n"
    assert _zip([1_000], ["translated"], ["original"]) == "[00:01.00] translated\n"


# ─── Detailed zip: backfilled-position report ────────────────────────────────


def test_zip_detailed_ideal_zip_reports_zero_backfilled() -> None:
    translated = ["", "Межзвёздный взрыв", "Я вернусь спасти вселенную"]
    document, backfilled = zip_timecodes_with_text_detailed(
        _FUZZY_TIMECODES, translated, _FUZZY_ORIGINAL, {"ti": "Airbag"}
    )
    assert backfilled == 0
    assert document == (
        "[ti:Airbag]\n"
        "[00:00.00]\n"
        "[00:12.34] Межзвёздный взрыв\n"
        "[00:45.00] Я вернусь спасти вселенную\n"
    )


def test_zip_detailed_counts_dropped_line_backfills() -> None:
    document, backfilled = zip_timecodes_with_text_detailed(
        _FUZZY_TIMECODES, ["", "Межзвёздный взрыв"], _FUZZY_ORIGINAL, {}
    )
    assert backfilled == 1
    assert "[00:45.00] I am back to save the universe" in document


def test_zip_detailed_counts_blanked_non_empty_line_fallbacks() -> None:
    document, backfilled = zip_timecodes_with_text_detailed(
        _FUZZY_TIMECODES, ["", "  ", "Я вернусь спасти вселенную"], _FUZZY_ORIGINAL, {}
    )
    assert backfilled == 1
    assert "[00:12.34] In an interstellar burst" in document


def test_zip_detailed_never_counts_instrumental_gaps() -> None:
    document, backfilled = zip_timecodes_with_text_detailed(
        [0, 5_000], ["", ""], ["", ""], {}
    )
    assert backfilled == 0
    assert document == "[00:00.00]\n[00:05.00]\n"


def test_zip_detailed_matches_thin_wrapper_output() -> None:
    translated = ["", "Межзвёздный взрыв"]
    detailed_document, _ = zip_timecodes_with_text_detailed(
        _FUZZY_TIMECODES, translated, _FUZZY_ORIGINAL, {"ti": "Airbag"}
    )
    assert (
        _zip(_FUZZY_TIMECODES, translated, _FUZZY_ORIGINAL, {"ti": "Airbag"})
        == detailed_document
    )


def _zip(*args: object) -> str:
    """The serialized document of ``zip_timecodes_with_text_detailed``."""
    return zip_timecodes_with_text_detailed(*args)[0]  # type: ignore[arg-type]


def test_a_document_of_no_song_is_cut_off() -> None:
    repeated = parse_lrc("[00:01.00]" * 5000 + "a" * 100_000)
    assert len(repeated) == 100
    assert len(repeated[0].text) <= 1000
    assert len(parse_lrc("[00:01.00] a\n" * 50_000)) == 10_000
