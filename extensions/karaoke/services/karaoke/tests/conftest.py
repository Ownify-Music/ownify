"""The backend answering from memory, and two models that are easy to follow."""

from __future__ import annotations

import asyncio
import json
import subprocess
from collections.abc import AsyncIterator, Callable
from functools import cache
from pathlib import Path
from typing import Any

import httpx
import jsonschema
import numpy as np
import pytest

from app import jobs
from app.config import Settings
from app.main import create_app
from app.models import TOKENS, VOICE, WORDS

TOKEN = "karaoke-token"
HERE = Path(__file__).parent
_CONTRACT_PLACES = (
    # mounted into the image, or the file of the repository
    Path("/app/contracts/remote-extension.json"),
    *(p / "contracts" / "remote-extension.json" for p in HERE.parents),
)
LETTERS = " abcdefghijklmnopqrstuvwxyz'愛夢"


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


def ffmpeg(*args: str) -> bytes:
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", *args],
        check=True,
        capture_output=True,
    ).stdout


def song(path: Path, seconds: float = 10, *codec: str) -> Path:
    """Music on the left and a voice on the right side."""
    ffmpeg(
        "-f", "lavfi", "-i",
        f"aevalsrc=0.3*sin(2000*t)|0.3*sin(3000*t):s=44100:d={seconds}",
        *codec, str(path),
    )  # fmt: skip
    return path


def samples(path: Path) -> np.ndarray:
    data = ffmpeg("-i", str(path), "-f", "f32le", "-ac", "2", "-ar", "44100", "-")
    return np.frombuffer(data, np.float32).reshape(-1, 2).T


class VoiceModel:
    """The right side is the voice."""

    def run(self, _outputs: None, inputs: dict[str, np.ndarray]) -> list[np.ndarray]:
        mix = inputs["mix"]
        assert mix.shape == (1, 2, 343_980) and mix.dtype == np.float32
        stems = np.zeros((1, 4, *mix.shape[1:]), np.float32)
        stems[0, 3, 1] = mix[0, 1]
        return [stems]


class WordModel:
    """Hears ``sung``: letter → the seconds it sounds at."""

    def __init__(self) -> None:
        self.sung: list[tuple[str, float]] = []
        self.heard = 0.0

    def run(self, _outputs: None, inputs: dict[str, np.ndarray]) -> list[np.ndarray]:
        x = inputs["x"]
        assert x.shape[0] == 1 and x.dtype == np.float32
        # chunks of 20 s with 4 s before them
        begin = max(0.0, self.heard - 4)
        self.heard += 20
        found = np.full((1, x.shape[1] // 320, 40), -8.0, np.float32)
        found[..., 0] = 4.0
        for letter, at in self.sung:
            frame = round((at - begin) * 50)
            if 0 <= frame < found.shape[1]:
                found[0, frame, number_of(letter)] = 8.0
        return [found]


def number_of(letter: str) -> int:
    return 4 if letter == " " else 5 + LETTERS.index(letter)


class World:
    """Everything outside the container; ``broken`` lists breaches of the protocol."""

    def __init__(self, folder: Path) -> None:
        self.files: dict[str, bytes] = {}
        self.lyrics: dict[str, list[dict[str, Any]]] = {}
        self.words: dict[str, dict[str, Any]] = {}
        self.instrumentals: dict[str, bytes] = {}
        self.reports: list[dict[str, Any]] = []
        self.report_status = 204
        self.refuse: dict[str, int] = {}
        self.broken: list[str] = []
        self.model = WordModel()
        self.models = folder / "models"
        self.models.mkdir()

    @property
    def ends(self) -> list[dict[str, Any]]:
        return [r for r in self.reports if "result" in r or "error" in r]

    async def answer(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Extension-Token"] == TOKEN
        path = request.url.path.removeprefix("/api/v1/extension")
        body = await request.aread()
        track = request.url.params.get("path", "")
        if path in self.refuse:
            return httpx.Response(self.refuse[path], json={"code": "x"})
        if path == "/lyrics":
            lines = self.lyrics.get(track)
            if lines is None:
                return httpx.Response(404)
            return httpx.Response(200, json={"language": None, "lines": lines})
        if path == "/files":
            return httpx.Response(200, content=self.files[track])
        if path == "/files/instrumental":
            self.instrumentals[track] = body
            return httpx.Response(204)
        if path == "/lyrics/words":
            words = json.loads(body)
            self.broken += problems("WordTimes", words)
            self.words[words["path"]] = words
            return httpx.Response(204)
        report = json.loads(body)
        assert path.startswith("/jobs/")
        self.broken += problems("JobReport", report)
        self.reports.append(report)
        return httpx.Response(self.report_status)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    world = World(tmp_path)
    (world.models / TOKENS.name).write_text(
        "<s> 0\n" + "".join(f"{letter} {number_of(letter)}\n" for letter in LETTERS),
        encoding="utf-8",
    )

    def path(_store: Any, file: Any, _told: Any = None) -> Path:
        return world.models / file.name

    def load(path: Path, _threads: int) -> Any:
        return {VOICE.name: VoiceModel(), WORDS.name: world.model}[path.name]

    monkeypatch.setattr("app.models.ModelStore.path", path)
    monkeypatch.setattr(jobs, "load", load)
    monkeypatch.setattr(jobs, "REPORT_SECONDS", 0.01)
    return world


Act = Callable[..., Any]


@pytest.fixture
async def container(world: World) -> AsyncIterator[httpx.AsyncClient]:
    """The backend's client of a running container; its messages are checked."""
    app = create_app(
        Settings(token=TOKEN, core_url="http://core:8000", models_dir=world.models),
        httpx.AsyncClient(transport=httpx.MockTransport(world.answer)),
    )
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://karaoke",
            headers={"X-Extension-Token": TOKEN},
        ) as client,
    ):
        yield client
    assert world.broken == []


def target(*paths: str) -> dict[str, Any]:
    tracks = [{"title": Path(path).stem, "path": path} for path in paths]
    return {"kind": "album", "id": "al-1", "tracks": tracks}


@pytest.fixture
def act(container: httpx.AsyncClient, world: World) -> Act:
    """Start an action and wait for its end."""

    async def run(action: str, *paths: str, locale: str = "en") -> dict[str, Any]:
        body = {
            "job_id": "job-1", "locale": locale, "settings": {},
            "target": target(*paths),
        }  # fmt: skip
        assert problems("ActionCall", body) == []
        before = len(world.ends)
        response = await container.post(f"/actions/{action}", json=body)
        assert response.status_code == 202, response.text
        for _ in range(2000):
            if len(world.ends) > before:
                return world.ends[-1]
            await asyncio.sleep(0.01)
        raise AssertionError("the job did not end")

    return run
