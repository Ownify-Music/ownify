"""Every internal call that names the person it acts for."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import httpx
from fastapi import APIRouter, FastAPI

from app.access.people import People
from app.api.deps import ACTING_USER, FOR_STRANGERS
from app.core.problems import register_problem_handlers

HEADER = "x-internal-token"


async def answers_of_internal_calls(
    router: APIRouter, people: People, token: str, telegram_user_id: int
) -> dict[str, tuple[int, str | None]]:
    """What each call says when it acts for this person, by method and path."""
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.state.people = people
    answers: dict[str, tuple[int, str | None]] = {}
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={HEADER: token},
    ) as client:
        for method, path, where in _calls(app.openapi()):
            named = {ACTING_USER: telegram_user_id}
            url = path.replace(f"{{{ACTING_USER}}}", str(telegram_user_id))
            answer = await client.request(
                method,
                url.replace("{", "").replace("}", ""),
                params=named if where == "query" else None,
                json=named if where == "body" else None,
            )
            answers[f"{method} {path}"] = (
                answer.status_code,
                answer.json().get("code"),
            )
    return answers


def _calls(document: dict[str, Any]) -> Iterator[tuple[str, str, str]]:
    schemas = document["components"]["schemas"]
    for path, methods in document["paths"].items():
        if path.endswith(FOR_STRANGERS):
            continue
        for method, operation in methods.items():
            parameters = {
                parameter["name"].lower(): parameter["in"]
                for parameter in operation.get("parameters", [])
            }
            if HEADER not in parameters:
                continue
            body = operation.get("requestBody", {}).get("content", {})
            schema = body.get("application/json", {}).get("schema", {})
            fields = schemas.get(schema.get("$ref", "").rpartition("/")[2], schema)
            if ACTING_USER in parameters:
                yield method.upper(), path, parameters[ACTING_USER]
            elif ACTING_USER in fields.get("properties", {}):
                yield method.upper(), path, "body"
