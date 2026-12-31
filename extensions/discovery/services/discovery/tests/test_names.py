from __future__ import annotations

import pytest

from app.names import key, same_artist, same_title, versions


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("Кино", "Kino"),
        ("Мумий Тролль", "Mumiy Troll"),
        ("The Beatles", "Beatles"),
        ("Björk", "Bjork"),
        ("Simon & Garfunkel", "Simon and Garfunkel"),
        ("Gorillaz feat. De La Soul", "Gorillaz"),
        ("Kino & Igor Vdovin", "Кино"),
        ("Сплин", "Splin"),
        ("Земфира", "Zemfira"),
        ("Щенки", "Schenki"),
    ],
)
def test_one_artist(left: str, right: str) -> None:
    assert same_artist(left, right)
    assert same_artist(right, left)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("Radiohead", "Vitamin String Quartet"),
        ("ABC", "ABD"),
        ("Кино", "Кони"),
        ("", ""),
    ],
)
def test_other_artists(left: str, right: str) -> None:
    assert not same_artist(left, right)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("Утекай", "Utekaj"),
        ("Airbag", "Airbag (Remastered)"),
        ("Airbag", "Airbag - 2017 Remaster"),
        ("One More Time (feat. Romanthony)", "One More Time"),
        ("Blue Monday (Original Mix)", "Blue Monday"),
        ("Creep (Live)", "Creep - Live at Reading"),
        ("Стук (Одно лишь слово)", "Стук"),
    ],
)
def test_one_song(left: str, right: str) -> None:
    assert same_title(left, right)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("Creep", "Creep (Live)"),
        ("Creep", "Creep (Karaoke Version)"),
        ("Creep", "Creep (Acoustic)"),
        ("Утекай", "Утекай (тел/факс микс)"),
        ("One More Time", "One More Time (12 Mix)"),
        ("Part I", "Part II"),
        ("Утекай", "Время утекай"),
    ],
)
def test_other_songs(left: str, right: str) -> None:
    assert not same_title(left, right)


def test_a_word_of_the_title_is_not_a_version() -> None:
    assert versions("Live and Let Die") == frozenset()
    assert versions("Cover Me") == frozenset()


def test_the_key_is_the_same_in_both_scripts() -> None:
    assert key("Кино", "Утекай (Remastered)") == key("Kino", "Utekaj")
