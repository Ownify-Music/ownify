"""A line sung again keeps its translation."""

from __future__ import annotations

from app.lyrics.repeated_lines import agree_on_repeated_lines, same_translations


def test_the_most_frequent_translation_wins() -> None:
    originals = ["Come back", "la", "come back,", "Come back?", "Come  back.", ""]
    given = ["Вернись", "ла", "Возвращайся", "Вернёшься?", "Возвращайся", ""]
    assert same_translations(originals, given) == [
        "Возвращайся",
        "ла",
        "Возвращайся",
        "Вернёшься?",
        "Возвращайся",
        "",
    ]


def test_of_equals_the_first_and_no_vote_for_a_missing_one() -> None:
    assert same_translations(["a", "a", "a"], ["", "x", "y"]) == ["x", "x", "x"]
    assert same_translations(["a", "a"], ["x"]) == ["x"]


def test_only_the_translated_half_of_bilingual_lines_changes() -> None:
    originals = ["AC / DC", "ac / dc", "AC / DC", "la", "la"]
    lines = ["AC / DC / Эй", "ac / dc / Ой", "", "la", "la / ла"]
    assert agree_on_repeated_lines(originals, lines, bilingual=True) == [
        "AC / DC / Эй",
        "ac / dc / Эй",
        "AC / DC / Эй",
        # the model gave no translation here on purpose, or none at all
        "la",
        "la / ла",
    ]
    assert agree_on_repeated_lines(["a"], [], bilingual=True) == []
