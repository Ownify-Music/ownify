"""Editions of one album, and albums that only look alike."""

from __future__ import annotations

import pytest

from app.library.editions import edition_key, edition_title, same_release


@pytest.mark.parametrize(
    ("title", "base"),
    [
        ("Nevermind (Deluxe Edition)", "Nevermind"),
        ("Nevermind [2011 Remaster]", "Nevermind"),
        ("Nevermind (Super Deluxe) [2011]", "Nevermind"),
        ("Nevermind - Remastered 2011", "Nevermind"),
        ("Nevermind (30th Anniversary Super Deluxe Edition)", "Nevermind"),
        ("Nevermind Deluxe Edition", "Nevermind"),
        ("Nevermind 20th Anniversary Edition", "Nevermind"),
        ("Группа крови (Юбилейное издание)", "Группа крови"),
        ("Группа крови (Ремастеринг 2019)", "Группа крови"),
        ("Группа крови: Deluxe Edition", "Группа крови"),
        ("The Wall (Remastered) [Bonus Tracks]", "The Wall"),
    ],
)
def test_edition_words_go(title: str, base: str) -> None:
    assert edition_title(title) == base


@pytest.mark.parametrize(
    "title",
    [
        "Fearless (Taylor's Version)",
        "Nevermind (Live)",
        "MTV Unplugged in New York (Live Acoustic)",
        "Demo 1992",
        "1989",
        "Deluxe",
        "Gold",
        "Special Edition",
        "OK Computer OKNOTOK 1997 2017",
        "In Rainbows - From the Basement",
        "Чёрный альбом",
        "Extended Play Remixes",
        "Vol. 3: (The Subliminal Verses)",
    ],
)
def test_other_words_stay(title: str) -> None:
    assert edition_title(title) == title


def test_keys_and_shop_suffixes() -> None:
    assert edition_key("The Wall (Remastered 2011)") == edition_key("Wall")
    assert edition_key("Nevermind (Live)") != edition_key("Nevermind")
    assert same_release("Жатва - Single", "Жатва")
    assert same_release("Жатва (EP)", "Zhatva")
    assert not same_release("Баста 3", "Баста 2")
