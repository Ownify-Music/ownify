"""Names of messy files: placeholders, broken Cyrillic, file and folder names."""

import pytest

from app.inbox.file_names import (
    FolderGuess,
    NameGuess,
    disc_of_folder,
    is_only_a_disc,
    read_file_name,
    read_folder_name,
)
from app.inbox.spelling import repaired, usable


def _broken(text: str) -> str:
    return text.encode("cp1251").decode("latin-1")


@pytest.mark.parametrize(
    "text", ["Кино", "Группа крови", "Ёлка", "Мумий Тролль - Утекай (live)", "Агата"]
)
def test_broken_cyrillic_is_put_right(text: str) -> None:
    assert repaired(_broken(text)) == text


@pytest.mark.parametrize(
    "text",
    ["Björk", "Sigur Rós", "Été", "Motörhead", "Ágætis byrjun", "Кино", "Queen", ""],
)
def test_other_names_stay(text: str) -> None:
    assert repaired(text) == text


@pytest.mark.parametrize(
    "text",
    [
        "Track 01", "track_5", "AudioTrack 12", "Дорожка 3", "Unknown Artist",
        "Unknown", "[unknown]", "<Unknown>", "Неизвестный исполнитель", "...", " ", "",
        None, _broken("Неизвестен"),
    ],
)  # fmt: skip
def test_placeholders_are_no_names(text: str | None) -> None:
    assert usable(text, title=True) is None


@pytest.mark.parametrize(
    "text", ["Track", "Unknown Pleasures", "The Unknown", "Безумие", "Untitled"]
)
def test_names_that_look_like_placeholders(text: str) -> None:
    assert usable(text) == text


def test_a_number_is_a_title_but_no_artist() -> None:
    assert usable("1979", title=True) == "1979"
    assert usable("1979") is None


@pytest.mark.parametrize(
    ("stem", "expected"),
    [
        ("01 - Artist - Title", NameGuess(("Artist", "Title"), 1)),
        ("01. Title", NameGuess(("Title",), 1)),
        ("01 Title", NameGuess(("Title",), 1)),
        ("[07] Title", NameGuess(("Title",), 7)),
        ("1-05 Title", NameGuess(("Title",), 5, 1)),
        ("2.11 - Title", NameGuess(("Title",), 11, 2)),
        ("205 - Title", NameGuess(("Title",), 5, 2)),
        ("03_Some_Title", NameGuess(("Some Title",), 3)),
        ("Artist - 04 - Title", NameGuess(("Artist", "Title"), 4)),
        ("Artist - Album - 04 - Title", NameGuess(("Artist", "Album", "Title"), 4)),
        ("Artist - Title", NameGuess(("Artist", "Title"))),
        ("Artist \u2013 Title", NameGuess(("Artist", "Title"))),
        ("99 Problems", NameGuess(("99 Problems",))),
        ("Jay-Z - 99 Problems", NameGuess(("Jay-Z", "99 Problems"))),
        ("12", NameGuess((), 12)),
    ],
)
def test_file_names(stem: str, expected: NameGuess) -> None:
    assert read_file_name(stem) == expected


def test_a_number_counts_when_the_others_have_one() -> None:
    assert read_file_name("10 Song", numbered=True) == NameGuess(("Song",), 10)
    assert read_file_name("10 Song") == NameGuess(("10 Song",))


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Artist - Album (1999)", FolderGuess("Artist", "Album", True)),
        ("Artist - Album (1999) [FLAC 24-96]", FolderGuess("Artist", "Album", True)),
        ("Artist - 1999 - Album", FolderGuess("Artist", "Album", True)),
        ("1999 - Album", FolderGuess(None, "Album", True)),
        ("Album (2011 Remaster)", FolderGuess(None, "Album (2011 Remaster)", True)),
        ("Album (Deluxe Edition)", FolderGuess(None, "Album (Deluxe Edition)")),
        ("Artist_-_Album_(MP3)", FolderGuess("Artist", "Album", True)),
        ("Album", FolderGuess(None, "Album")),
        ("1984", FolderGuess(None, "1984")),
        ("Music", FolderGuess()),
        ("Новое", FolderGuess()),
    ],
)
def test_folder_names(name: str, expected: FolderGuess) -> None:
    assert read_folder_name(name) == expected


def test_disc_folders() -> None:
    assert disc_of_folder("CD1") == 1
    assert disc_of_folder("Album (Disc 2)") == 2
    assert disc_of_folder("Диск 3") == 3
    assert disc_of_folder("Discovery") is None
    assert is_only_a_disc("disc_2")
    assert not is_only_a_disc("Album CD1")
