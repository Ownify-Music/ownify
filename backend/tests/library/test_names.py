"""Name folding, transliteration variants and matching."""

from __future__ import annotations

import pytest

from app.library.names import fold, names_match, transliterated, variants


@pytest.mark.parametrize(
    ("name", "folded"),
    [
        ("The Kino", "kino"),
        ("Ёлка", "елка"),
        ("  Мещера!! ", "мещера"),
        ("Beyoncé", "beyonce"),
    ],
)
def test_fold(name: str, folded: str) -> None:
    assert fold(name) == folded


def test_cyrillic_variants_include_the_band_spellings() -> None:
    forms = variants("Мещера")

    assert forms[0] == "мещера"
    assert forms[1] == "meschera"  # the most common spelling comes first
    assert {"meshchera", "meshera"} <= set(forms)
    assert len(forms) <= 8
    assert variants("Мещера") == forms  # deterministic


def test_latin_variants_read_back_into_cyrillic() -> None:
    assert variants("Meschera") == ("meschera", "мещера")
    assert variants("Zhatva")[1] == "жатва"


def test_transliterated() -> None:
    assert transliterated("мещера жатва") == "meschera zhatva"
    assert transliterated("meschera") == "мещера"
    assert transliterated("12345") is None


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("Мещера", "Meschera"),
        ("Meschera", "Мещера"),
        ("Мещера", "Meshchera"),
        ("Хаски", "Haski"),
        ("Цой", "Tsoy"),
        ("Кино", "KINO"),
        ("Жатва", "Zhatva"),
    ],
)
def test_names_match_across_scripts(left: str, right: str) -> None:
    assert names_match(left, right)


def test_names_match_through_aliases() -> None:
    assert not names_match("Мещера", "Meshtchera")
    assert names_match("Мещера", "Meshtchera", aliases=["Meshtchera"])


def test_fuzzy_only_when_asked_and_never_for_short_names() -> None:
    assert names_match("Metallica", "Metallicca", fuzzy=True)
    assert not names_match("Metallica", "Metallicca")
    assert not names_match("Kino", "Kina", fuzzy=True)
    assert not names_match("Part I", "Part II")


def test_short_i_survives_folding() -> None:
    assert fold("Цой") == "цой"
    assert fold("Beyoncé") == "beyonce"
