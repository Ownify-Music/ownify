"""A fake container checked against ``contracts/remote-extension.json``.

Every request it gets and every answer it gives must be in the contract, so a
fake that drifts from the protocol fails the test that uses it.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any

import httpx

from app.remote.client import RemoteAddress, RemoteClient
from app.remote.directory import RemoteDirectory

CONTRACT = Path(__file__).resolve().parents[2] / "contracts" / "remote-extension.json"
TOKEN = "demo-token"
ADDRESS = RemoteAddress("demo", "http://demo:8100", TOKEN)

_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "array": (list,),
    "object": (dict,),
    "null": (type(None),),
}


def mounted() -> bool:
    return CONTRACT.exists()


@cache
def document() -> dict[str, Any]:
    return json.loads(CONTRACT.read_text(encoding="utf-8"))


def schema_problems(value: Any, schema: dict[str, Any], where: str = "$") -> list[str]:
    """Differences between ``value`` and a JSON schema of the contract."""
    if "$ref" in schema:
        schema = document()["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    options = schema.get("anyOf") or schema.get("oneOf")
    if options:
        found = [schema_problems(value, option, where) for option in options]
        return [] if any(not item for item in found) else min(found, key=len)
    if "const" in schema and value != schema["const"]:
        return [f"{where}: {value!r} is not {schema['const']!r}"]
    if "enum" in schema and value not in schema["enum"]:
        return [f"{where}: {value!r} not in {schema['enum']}"]
    types = _TYPES.get(schema.get("type", ""), (object,))
    if not isinstance(value, types) or (isinstance(value, bool) and int in types):
        return [f"{where}: {value!r} is not {schema['type']}"]
    if isinstance(value, dict):
        return _object_problems(value, schema, where)
    if isinstance(value, list):
        return [
            problem
            for index, item in enumerate(value)
            for problem in schema_problems(item, schema["items"], f"{where}[{index}]")
        ]
    return []


def _object_problems(value: dict, schema: dict[str, Any], where: str) -> list[str]:
    fields = schema.get("properties", {})
    extra = schema.get("additionalProperties", not fields)
    problems = [
        f"{where}: missing {name!r}"
        for name in schema.get("required", [])
        if name not in value
    ]
    for name, item in value.items():
        if name in fields:
            problems += schema_problems(item, fields[name], f"{where}.{name}")
        elif isinstance(extra, dict):
            problems += schema_problems(item, extra, f"{where}.{name}")
        elif not extra:
            problems.append(f"{where}: {name!r} is not in the contract")
    return problems


def exchange_problems(
    caller: str, method: str, path: str, body: Any, status: int, answer: Any
) -> list[str]:
    """What is wrong with one call and its answer."""
    for call in document()["calls"]:
        pattern = re.sub(r"\{[^}]+\}", "[^/]+", call["path"])
        if (call["from"], call["method"]) == (caller, method) and re.fullmatch(
            pattern, path
        ):
            break
    else:
        return [f"{method} {path} is not in the contract"]
    problems = []
    if call["body"]:
        problems += schema_problems(body, {"$ref": call["body"]}, "body")
    if str(status) not in call["answers"]:
        return [*problems, f"{method} {path}: {status} is not in the contract"]
    model = call["answers"][str(status)]
    if model:
        problems += schema_problems(answer, {"$ref": model}, "answer")
    return problems


def manifest(**changes: Any) -> dict[str, Any]:
    """A manifest with one of everything."""
    return {
        "protocol": 1,
        "name": "demo",
        "version": "1.0",
        "title": {"en": "Demo", "ru": "Демо"},
        "needs": ["llm", "library"],
        "settings": [
            {
                "key": "loud",
                "type": "boolean",
                "label": {"en": "Loud"},
                "default": True,
            },
            {
                "key": "mood",
                "type": "select",
                "label": {"en": "Mood", "ru": "Настроение"},
                "default": "calm",
                "options": [
                    {"value": "calm", "label": {"en": "Calm", "ru": "Спокойное"}},
                    {"value": "wild", "label": {"en": "Wild"}},
                ],
            },
            {
                "key": "count",
                "type": "number",
                "label": {"en": "Count"},
                "default": 5,
                "min": 3,
                "max": 10,
            },
        ],
        "actions": [
            {
                "id": "similar",
                "label": {"en": "Similar", "ru": "Похожее"},
                "targets": ["album", "request", "track"],
                "icon": "radar",
            },
            {"id": "page_only", "label": {"en": "Pick"}},
        ],
        "events": ["track.imported"],
        **changes,
    }


Answer = tuple[int, Any]


class RemoteFake:
    """Serves scripted answers; records and checks every exchange."""

    def __init__(self) -> None:
        self.manifest: Any = manifest()
        self.routes: dict[str, Callable[[Any], Answer]] = {}
        self.calls: list[tuple[str, Any]] = []
        self.problems: list[str] = []
        self.down = False
        # answers that break the contract on purpose
        self.lenient = False

    def on(self, path: str, status: int, answer: Any = None) -> None:
        self.routes[path] = lambda _body: (status, answer)

    def bodies(self, path: str) -> list[Any]:
        return [body for called, body in self.calls if called == path]

    def _respond(self, request: httpx.Request) -> httpx.Response:
        if self.down:
            raise httpx.ConnectError("no such host", request=request)
        path = request.url.path
        body = json.loads(request.content) if request.content else None
        self.calls.append((path, body))
        if request.headers.get("X-Extension-Token") != TOKEN:
            self.problems.append(f"{path} without the token")
        if path == "/manifest":
            status, answer = 200, self.manifest
        else:
            status, answer = self.routes.get(path, lambda _body: (202, None))(body)
        if mounted() and not self.lenient:
            self.problems += exchange_problems(
                "core", request.method, path, body, status, answer
            )
        if isinstance(answer, bytes):
            return httpx.Response(status, content=answer)
        return httpx.Response(status, json=answer)

    def http(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self._respond))

    def client(self) -> RemoteClient:
        return RemoteClient(self.http())

    async def directory(self) -> RemoteDirectory:
        """The directory with this container's manifest read."""
        directory = RemoteDirectory(self.client(), [ADDRESS])
        await directory.refresh_all()
        return directory
