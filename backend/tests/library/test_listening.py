"""What was played lately, from the dates Navidrome keeps."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.library.listening import MAX_ALBUMS, ListeningHistory

NOW = datetime(2026, 12, 24, 12, 0, tzinfo=UTC)


def _song(title: str, played: str | None, plays: int = 1) -> dict[str, Any]:
    song: dict[str, Any] = {"title": title, "artist": "Kino", "album": "Night"}
    return {**song, "played": played, "playCount": plays} if played else song


class _Navidrome:
    def __init__(self, albums: dict[str, tuple[str | None, list[Any]]]) -> None:
        self.albums = albums
        self.opened: list[str] = []

    async def get_album_list(self, kind: str, size: int, offset: int) -> Any:
        assert (kind, size, offset) == ("recent", MAX_ALBUMS, 0)
        return {
            "album": [
                {"id": key, **({"played": played} if played else {})}
                for key, (played, _) in self.albums.items()
            ]
        }

    async def get_album(self, album_id: str) -> Any:
        self.opened.append(album_id)
        return {"id": album_id, "song": self.albums[album_id][1]}


async def _played(navidrome: _Navidrome, limit: int = 50) -> list[str]:
    history = ListeningHistory(navidrome, clock=lambda: NOW)  # type: ignore[arg-type]
    return [song.title for song in await history.played(7, limit)]


async def test_the_most_played_of_the_last_days_come_first() -> None:
    navidrome = _Navidrome(
        {
            "a": (
                "2026-12-24T10:00:00Z",
                [
                    _song("Once", "2026-12-24T10:00:00Z"),
                    _song("Often", "2026-12-20T10:00:00.123456789Z", 9),
                    _song("Long ago", "2026-11-01T10:00:00Z", 50),
                    _song("Never", None),
                ],
            ),
            "b": ("2026-12-23T10:00:00Z", [_song("Earlier", "2026-12-23T10:00:00Z")]),
            "old": ("2026-10-01T10:00:00Z", [_song("Old", "2026-10-01T10:00:00Z")]),
            "new": (None, [_song("Unplayed", None)]),
        }
    )

    assert await _played(navidrome) == ["Often", "Once", "Earlier"]
    assert sorted(navidrome.opened) == ["a", "b"]
    assert await _played(navidrome, limit=1) == ["Often"]


async def test_without_plays_the_answer_is_empty() -> None:
    assert await _played(_Navidrome({})) == []
    assert await _played(_Navidrome({"a": (None, [_song("X", None)])})) == []
