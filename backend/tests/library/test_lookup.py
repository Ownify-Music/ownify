"""Which tracks the library has, asked by artist and title."""

from __future__ import annotations

from typing import Any

import pytest

from app.library.lookup import TTL_SECONDS, LibraryLookup, same_track


@pytest.mark.parametrize(
    ("left", "right"),
    [
        (("Kino", "Night"), ("kino", "NIGHT")),
        (("Кино", "Звезда"), ("Kino", "Zvezda")),
        (("Nirvana", "Lithium"), ("Nirvana", "Lithium - Remastered 2011")),
        (("Drake feat. Rihanna", "Too Good"), ("Drake", "Too Good (feat. Rihanna)")),
        (("The Beatles", "Help!"), ("Beatles", "Help")),
        (("A, B & C", "Song"), ("A", "Song")),
    ],
)
def test_one_track_under_two_names(left: Any, right: Any) -> None:
    assert same_track(left, right)
    assert same_track(right, left)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        (("Nirvana", "Lithium"), ("Nirvana", "Lithium (Live)")),
        (("Nirvana", "Lithium"), ("Evanescence", "Lithium")),
        (("Pink Floyd", "Money"), ("Pink Floyd", "Time")),
    ],
)
def test_different_recordings_stay_different(left: Any, right: Any) -> None:
    assert not same_track(left, right)


class _Navidrome:
    def __init__(self) -> None:
        self.queries: list[str] = []

    async def search3(self, query: str) -> Any:
        self.queries.append(query)
        songs = [
            {"artist": "Kino", "title": "Zvezda (Live)", "albumId": "live"},
            {"id": "s-1", "artist": "Kino", "title": "Zvezda", "albumId": "al-1"},
        ]
        return {"song": songs} if "zvezda" in query.casefold() else {}


async def test_the_answer_keeps_the_order_and_is_remembered_for_a_minute() -> None:
    navidrome, now = _Navidrome(), [0.0]
    lookup = LibraryLookup(navidrome, clock=lambda: now[0])  # type: ignore[arg-type]
    pairs = [("Nobody", "Nothing"), ("Kino", "Zvezda"), ("", "Zvezda")]

    assert await lookup.find(pairs) == [None, "al-1", None]
    asked = len(navidrome.queries)
    assert await lookup.find_songs(pairs) == [None, ("s-1", "al-1"), None]
    assert await lookup.find(pairs) == [None, "al-1", None]
    assert len(navidrome.queries) == asked

    now[0] = TTL_SECONDS + 1
    await lookup.find(pairs)
    assert len(navidrome.queries) == 2 * asked


async def test_a_library_in_the_other_script_is_searched_too() -> None:
    navidrome = _Navidrome()
    lookup = LibraryLookup(navidrome)  # type: ignore[arg-type]

    assert await lookup.find([("Кино", "Звезда")]) == ["al-1"]
    assert len(navidrome.queries) == 2


class _Albums:
    async def search3(self, _query: str) -> Any:
        return {
            "album": [
                {"id": "1", "name": "Harvest", "artist": "Somebody", "songCount": 9},
                {
                    "id": "2",
                    "name": "Harvest (Deluxe Edition)",
                    "artist": "Artist",
                    "songCount": 9,
                },
            ]
        }


async def test_an_album_by_its_names_and_size() -> None:
    lookup = LibraryLookup(_Albums())
    assert await lookup.find_album("Artist feat. X", "Harvest", 9) == "2"
    assert await lookup.find_album("Artist", "Harvest", 10) is None
    assert await lookup.find_album("Artist", "Other") is None
