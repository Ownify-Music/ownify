"""The backend and both catalogs, answering from memory and from recordings."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import AsyncIterator, Callable
from functools import cache
from pathlib import Path
from typing import Any

import httpx
import jsonschema
import pytest

from app import catalogs
from app.config import Settings
from app.main import create_app

TOKEN = "radar-token"
HERE = Path(__file__).parent
_CONTRACT_PLACES = (
    # mounted into the image, or the file of the repository
    Path("/app/contracts/remote-extension.json"),
    *(p / "contracts" / "remote-extension.json" for p in HERE.parents),
)


@cache
def contract() -> dict[str, Any] | None:
    """The protocol, strict: a field it does not name is a mistake here."""
    path = next((p for p in _CONTRACT_PLACES if p.is_file()), None)
    if path is None:
        return None
    document = json.loads(path.read_text(encoding="utf-8"))
    for schema in document["schemas"].values():
        if "properties" in schema:
            schema.setdefault("additionalProperties", False)
    return document


def problems(model: str, value: Any) -> list[str]:
    """How ``value`` breaks a schema of the protocol."""
    document = contract()
    if document is None:
        return []
    schema = {"schemas": document["schemas"], "$ref": f"#/schemas/{model}"}
    validator = jsonschema.Draft202012Validator(schema)
    return [f"{e.json_path}: {e.message}" for e in validator.iter_errors(value)]


def recording(name: str) -> Any:
    return json.loads((HERE / "recordings" / f"{name}.json").read_text("utf-8"))


def track(artist: str, title: str, number: int = 1) -> dict[str, Any]:
    """An item of a Deezer search."""
    return {
        "id": number,
        "title": title,
        "link": f"https://www.deezer.com/track/{number}",
        "preview": "https://cdnt-preview.dzcdn.net/x.mp3",
        "artist": {"name": artist},
        "album": {"title": "Album", "cover_medium": "https://cdn/250.jpg"},
    }


class World:
    """Everything outside the container; ``broken`` lists breaches of the protocol."""

    def __init__(self) -> None:
        self.answers: list[str | int] = []
        self.asked: list[dict[str, Any]] = []
        self.played: dict[int, list[dict[str, Any]]] = {}
        self.album: dict[str, Any] | None = None
        self.owned: set[str] = set()
        self.previous: list[dict[str, Any]] = []
        self.reports: list[dict[str, Any]] = []
        self.report_status = 204
        self.library_down = False
        # "artist title" → what Deezer and iTunes answer
        self.deezer: dict[str, Any] = {}
        self.itunes: dict[str, Any] = {}
        self.deezer_down = False
        self.itunes_down = False
        self.searched: list[tuple[str, str]] = []
        self.broken: list[str] = []

    @property
    def end(self) -> dict[str, Any] | None:
        return next((r for r in self.reports if "result" in r or "error" in r), None)

    def know(self, *names: str) -> None:
        """Tracks both the model and Deezer name: ``Artist — Title``."""
        for number, name in enumerate(names, start=100):
            artist, title = name.split(" — ")
            self.deezer[f"{artist} {title}"] = {"data": [track(artist, title, number)]}

    def answer(self, request: httpx.Request) -> httpx.Response:
        host, path = request.url.host, request.url.path
        if host == "api.deezer.com":
            return self._deezer(request)
        if host == "itunes.apple.com":
            return self._itunes(request)
        assert request.headers["X-Extension-Token"] == TOKEN
        return self._core(request, path.removeprefix("/api/v1/extension"))

    def _deezer(self, request: httpx.Request) -> httpx.Response:
        if self.deezer_down:
            raise httpx.ConnectTimeout("", request=request)
        if request.url.path == "/search/track":
            query = request.url.params["q"]
            self.searched.append(("deezer", query))
            return httpx.Response(200, json=self.deezer.get(query, {"data": []}))
        found = self.deezer.get(request.url.path, recording("deezer_no_track"))
        return httpx.Response(200, json=found)

    def _itunes(self, request: httpx.Request) -> httpx.Response:
        if self.itunes_down:
            return httpx.Response(403)
        query = request.url.params.get("term") or request.url.params["id"]
        self.searched.append(("itunes", query))
        return httpx.Response(200, json=self.itunes.get(query, {"results": []}))

    def _core(self, request: httpx.Request, path: str) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        if path == "/llm":
            self.broken += problems("LlmRequest", body)
            self.asked.append(body)
            answer = self.answers.pop(0)
            if isinstance(answer, int):
                return httpx.Response(answer, json={"code": "x"})
            return httpx.Response(200, json={"text": answer})
        if path == "/library/lookup":
            if self.library_down:
                return httpx.Response(502)
            self.broken += problems("LookupRequest", body)
            found = [
                "al-1" if f"{t['artist']} — {t['title']}" in self.owned else None
                for t in body["tracks"]
            ]
            return httpx.Response(200, json={"found": found})
        if path == "/library/played":
            days = int(request.url.params["days"])
            return httpx.Response(200, json={"tracks": self.played.get(days, [])})
        if path.startswith("/library/albums/"):
            return httpx.Response(200 if self.album else 404, json=self.album)
        if path.endswith("/previous"):
            return httpx.Response(200, json={"results": self.previous})
        assert re.fullmatch(r"/jobs/[^/]+", path)
        self.broken += problems("JobReport", body)
        self.reports.append(body)
        return httpx.Response(self.report_status)


@pytest.fixture
def world() -> World:
    return World()


Act = Callable[..., Any]


@pytest.fixture
async def container(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[httpx.AsyncClient]:
    """The backend's client of a running container; its messages are checked."""
    monkeypatch.setattr(catalogs, "_ITUNES_PAUSE", 0.0)
    outside = httpx.AsyncClient(transport=httpx.MockTransport(world.answer))
    settings = Settings(token=TOKEN, core_url="http://core:8000")
    app = create_app(settings, outside)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://discovery",
            headers={"X-Extension-Token": TOKEN},
        ) as client,
    ):
        yield client
    assert world.broken == []


@pytest.fixture
def act(container: httpx.AsyncClient, world: World) -> Act:
    """Start an action and wait for its end."""

    async def run(action: str, **call: Any) -> dict[str, Any]:
        body = {"job_id": "job-1", "locale": "en", "settings": {}, **call}
        assert problems("ActionCall", body) == []
        response = await container.post(f"/actions/{action}", json=body)
        assert response.status_code == 202, response.text
        for _ in range(500):
            if world.end is not None:
                return world.end
            await asyncio.sleep(0.01)
        raise AssertionError("the job did not end")

    return run
