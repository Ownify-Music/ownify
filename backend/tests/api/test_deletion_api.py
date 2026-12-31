"""The deletion endpoints: who asks, what is refused and how."""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.api.deps import (
    get_library_deletion,
    get_session_factory,
    verify_internal_token,
    verify_tma_user,
)
from app.api.v1.router import router
from app.core.errors import ExternalServiceError
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.db.models import Request
from app.library.deletion import DeletionRefusedError

ANSWER = {
    "items": [{"kind": "album", "id": "al", "title": "One", "tracks": 2}],
    "tracks": 2,
    "free_bytes": 200,
}


class _Deletion:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls: list[Any] = []

    async def _do(self, *args: Any) -> dict[str, Any]:
        self.calls.append(args)
        if self.error:
            raise self.error
        return dict(ANSWER)

    preview = delete = preview_request = delete_request = _do


class _Session:
    async def __aenter__(self) -> _Session:
        return self

    async def __aexit__(self, *_: object) -> None: ...

    async def execute(self, _stmt: Any) -> Any:
        class _Result:
            def scalar_one_or_none(self) -> Request:
                return Request(id="r1", telegram_user_id=7, source_type="library")

        return _Result()


async def _call(
    service: _Deletion, method: str, path: str, **options: Any
) -> httpx.Response:
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.dependency_overrides[verify_tma_user] = lambda: TmaUser(id=7, first_name="A")
    app.dependency_overrides[verify_internal_token] = lambda: None
    app.dependency_overrides[get_library_deletion] = lambda: service
    app.dependency_overrides[get_session_factory] = lambda: _Session
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        return await client.request(method, f"/api/v1{path}", **options)


async def test_the_mini_app_names_albums_and_songs() -> None:
    service = _Deletion()
    answer = await _call(
        service, "POST", "/tma/library/delete", json={"albums": ["al"], "songs": ["s"]}
    )
    assert answer.status_code == 200
    assert (answer.json()["tracks"], answer.json()["failed"]) == (2, [])
    assert service.calls == [(["al"], ["s"], 7)]


@pytest.mark.parametrize("body", [{}, {"albums": ["a"] * 60, "songs": ["s"] * 60}])
async def test_nothing_and_too_much(body: Any) -> None:
    answer = await _call(_Deletion(), "POST", "/tma/library/delete/preview", json=body)
    assert answer.status_code == 422


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (DeletionRefusedError("busy"), 409, "album_busy"),
        (DeletionRefusedError("not_registered"), 409, "not_registered"),
        (DeletionRefusedError("not_allowed"), 403, "admin_only"),
        (
            ExternalServiceError("x", details={"subsonic_code": 70}),
            404,
            "library_item_not_found",
        ),
    ],
)
async def test_refusals(error: Exception, status: int, code: str) -> None:
    answer = await _call(
        _Deletion(error), "POST", "/tma/library/delete", json={"albums": ["al"]}
    )
    assert (answer.status_code, answer.json()["code"]) == (status, code)


async def test_the_bot_names_a_request_of_its_user() -> None:
    service = _Deletion()
    path = "/requests/r1/deletion?telegram_user_id={}"
    assert (await _call(service, "GET", path.format(7))).json()["free_bytes"] == 200
    assert (await _call(service, "GET", path.format(8))).status_code == 403
    done = await _call(service, "DELETE", "/requests/r1/files?telegram_user_id=7")
    assert done.status_code == 200
    assert service.calls == [("r1", 7), ("r1", 7)]
