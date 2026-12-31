"""Tests for the `/stats` handler and its message."""

from types import SimpleNamespace
from typing import Any

from tests.contract import check_response

from app.core.backend_client import BackendError
from app.core.texts import use_locale
from app.features.library.handlers import on_stats
from app.features.library.messages import msg_stats

STATS: dict[str, Any] = {
    "artists": 89,
    "albums": 142,
    "tracks": 1847,
    "size_bytes": 47 * 1024**3,
    "lyrics": {"translated": 1602, "synced": 1210, "plain": 300, "instrumental": 5},
    "genres": [
        {"name": "R&B", "albums": 9, "tracks": 90},
        {"name": "Post-punk", "albums": 5, "tracks": 50},
    ],
}


class FakeMessage:
    def __init__(self) -> None:
        self.from_user = SimpleNamespace(id=1)
        self.answers: list[str] = []

    async def answer(self, text: str) -> None:
        self.answers.append(text)


class StubBackendClient:
    def __init__(self, exc: Exception | None = None) -> None:
        self.exc = exc

    async def get_library_stats(self) -> dict[str, Any]:
        if self.exc is not None:
            raise self.exc
        return check_response("GET", "/api/v1/stats", STATS)


async def test_the_library_in_numbers() -> None:
    message = FakeMessage()

    await on_stats(message, StubBackendClient())  # type: ignore[arg-type]

    assert message.answers == [
        "<b>📚 Your library</b>\n"
        "142 albums · 1,847 tracks · 89 artists\n"
        "💾 47 GB on disk\n"
        "📝 Lyrics: 1,602 translated, 1,210 synced\n"
        "🎼 R&amp;B · Post-punk"
    ]


async def test_a_backend_that_does_not_answer() -> None:
    message = FakeMessage()

    await on_stats(message, StubBackendClient(BackendError(None, "down")))  # type: ignore[arg-type]

    assert message.answers == [
        "🛠 Backend is unavailable. Please try again later.",
    ]


def test_parts_that_are_missing_are_left_out() -> None:
    nothing = dict.fromkeys(STATS)
    with use_locale("en"):
        assert msg_stats(nothing) == (
            "<b>📚 Your library</b>\n"
            "⚠️ Navidrome did not answer: no albums and genres for now"
        )
        assert "🎼" not in msg_stats({**STATS, "genres": []})
