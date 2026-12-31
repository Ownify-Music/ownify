"""Every refusal of the API carries a problem code."""

from __future__ import annotations

import ast
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from pydantic import BaseModel

import app as backend
from app.core.errors import RateLimitExceededError
from app.core.problems import (
    Problem,
    ProblemError,
    core_problem_codes,
    register_problem_handlers,
)
from app.extensions import ExtensionRegistry
from app.main import create_app


class _Body(BaseModel):
    number: int


def _client(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )


@pytest.fixture
def small_app() -> FastAPI:
    app = FastAPI()
    register_problem_handlers(app)

    @app.get("/state")
    async def _state() -> None:
        raise ProblemError(409, Problem.WRONG_STATE, "No", params={"status": "queued"})

    @app.get("/missing")
    async def _missing() -> None:
        raise ProblemError(404, Problem.REQUEST_NOT_FOUND, "Request not found")

    @app.get("/limit")
    async def _limit() -> None:
        raise RateLimitExceededError(7)

    @app.post("/body")
    async def _body(body: _Body) -> None:
        return None

    return app


async def test_a_refusal_has_its_code_and_params(small_app: FastAPI) -> None:
    async with _client(small_app) as client:
        state = await client.get("/state")
        missing = await client.get("/missing")

    assert state.status_code == 409
    assert state.json() == {
        "detail": "No",
        "code": "wrong_state",
        "params": {"status": "queued"},
    }
    assert missing.json() == {
        "detail": "Request not found",
        "code": "request_not_found",
    }


async def test_a_rate_limit_says_how_long_to_wait(small_app: FastAPI) -> None:
    async with _client(small_app) as client:
        response = await client.get("/limit")

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "7"
    assert response.json()["code"] == "rate_limited"
    assert response.json()["params"] == {"seconds": 7}


async def test_a_validation_error_keeps_its_list(small_app: FastAPI) -> None:
    async with _client(small_app) as client:
        response = await client.post("/body", json={"number": "x"})

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert response.json()["detail"][0]["loc"] == ["body", "number"]


async def uncoded_refusals(app: FastAPI, known: set[str]) -> list[str]:
    """Routes that refuse an anonymous call without a known code."""
    found = []
    async with _client(app) as client:
        for route in app.routes:
            if not isinstance(route, APIRoute) or not route.path.startswith("/api/"):
                continue
            for method in route.methods:
                response = await client.request(method, route.path)
                refused = response.status_code >= 400
                if not refused or response.json().get("code") not in known:
                    found.append(f"{method} {route.path}: {response.text}")
    return found


def plain_http_errors(folder: Path) -> list[str]:
    """Places below ``folder`` that raise an ``HTTPException`` without a code."""
    return [
        f"{path.name}:{node.lineno}"
        for path in sorted(folder.rglob("*.py"))
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call)
        and getattr(node.func, "id", getattr(node.func, "attr", "")) == "HTTPException"
    ]


async def test_every_route_refuses_with_a_code() -> None:
    app = create_app(extensions=ExtensionRegistry())

    assert await uncoded_refusals(app, set(core_problem_codes())) == []


def test_no_refusal_is_raised_without_a_code() -> None:
    assert plain_http_errors(Path(backend.__file__).parent) == []
