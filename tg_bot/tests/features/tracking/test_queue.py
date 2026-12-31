"""`/queue`: what is under way for everybody."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

from tests.contract import check_response

from app.core.backend_client import BackendError
from app.features.tracking.handlers import QUEUE_LIMIT, on_queue


def _item(**fields: Any) -> dict[str, Any]:
    return {
        "request_id": None,
        "own": False,
        "person": None,
        "status": "importing",
        "request_type": "album",
        "artist_name": "Кино",
        "album_name": "Ночь",
        "track_title": None,
        "percent": None,
        "created_at": "2026-12-25T10:00:00+00:00",
        **fields,
    }


async def _answer(*items: dict[str, Any], total: int | None = None) -> str:
    queue = {"items": list(items), "total": total or len(items)}
    backend = AsyncMock()
    backend.get_queue.return_value = check_response("GET", "/api/v1/queue", queue)
    message = SimpleNamespace(from_user=SimpleNamespace(id=7), answer=AsyncMock())
    await on_queue(message, backend)  # type: ignore[arg-type]
    backend.get_queue.assert_awaited_once_with(7, QUEUE_LIMIT)
    return message.answer.await_args.args[0]


async def test_each_request_names_its_person_and_progress() -> None:
    text = await _answer(
        _item(person="Ann <3", percent=40.6),
        _item(own=True, request_id="a" * 32, request_type="track", track_title="Мама"),
        _item(),
        total=20,
    )

    title, first, second, third, more = text.split("\n\n")
    assert "Under way" in title
    assert first.startswith("<b>Кино — Ночь</b>\n")
    assert first.endswith(" · 40% · 👤 Ann &lt;3")
    assert second.startswith("<b>Кино — Мама</b>\n") and second.endswith("👤 you")
    # nobody known: no person at all
    assert "👤" not in third
    assert more == "… and 17 more"


async def test_an_empty_queue_and_a_silent_backend() -> None:
    assert await _answer() == "✅ Nothing is under way right now."

    message = SimpleNamespace(from_user=SimpleNamespace(id=7), answer=AsyncMock())
    backend = AsyncMock()
    backend.get_queue.side_effect = BackendError(503, "no answer")
    await on_queue(message, backend)  # type: ignore[arg-type]
    message.answer.assert_awaited_once()
