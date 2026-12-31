"""BackendClient keeps user-supplied ids inside one path segment."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from app.core.backend_client import BackendClient
from app.core.request_ids import is_request_id


def _client(seen: list[httpx.URL]) -> BackendClient:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url)
        return httpx.Response(200, json={})

    client = BackendClient("http://backend:8000", "secret")
    client._client = httpx.AsyncClient(
        base_url="http://backend:8000",
        headers={"X-Internal-Token": "secret"},
        transport=httpx.MockTransport(handler),
    )
    return client


@pytest.mark.asyncio
async def test_path_traversal_in_an_id_stays_one_segment() -> None:
    seen: list[httpx.URL] = []
    client = _client(seen)
    try:
        await client.get_request("../search?q=x", telegram_user_id=1)
    finally:
        await client.aclose()

    url = seen[0]
    assert url.path.startswith("/api/v1/requests/")
    assert url.raw_path.decode().startswith("/api/v1/requests/..%2Fsearch%3Fq%3Dx")
    assert "q" not in dict(url.params)


@pytest.mark.asyncio
async def test_track_number_is_quoted_too() -> None:
    seen: list[httpx.URL] = []
    client = _client(seen)
    kwargs: dict[str, Any] = {"telegram_user_id": 1}
    try:
        await client.get_lyrics_preview("a" * 32, "1/../x", **kwargs)  # type: ignore[arg-type]
    finally:
        await client.aclose()

    assert "1%2F..%2Fx" in seen[0].raw_path.decode()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012", True),
        ("9B2F6C1E4A7D4F0E8C3B5A6D7E8F9012", True),
        ("9b2f6c1e4a7d4f0e8c3b5a6d7e8f901", False),
        ("../search", False),
        ("", False),
        (None, False),
    ],
)
def test_is_request_id(value: str | None, expected: bool) -> None:
    assert is_request_id(value) is expected


@pytest.mark.asyncio
async def test_non_json_success_body_raises_backend_error() -> None:
    from app.core.backend_client import BackendError

    client = BackendClient("http://backend:8000", "secret")
    client._client = httpx.AsyncClient(
        base_url="http://backend:8000",
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, text="<html>")),
    )
    try:
        with pytest.raises(BackendError, match="non-JSON"):
            await client.get_request("a" * 32, telegram_user_id=1)
    finally:
        await client.aclose()
