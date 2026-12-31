"""Fetching the models."""

from __future__ import annotations

import hashlib
from pathlib import Path

import httpx
import pytest

from app import models
from app.config import Settings
from app.models import ModelError, ModelFile, ModelStore

DATA = b"model" * 1000
FILE = ModelFile(
    "m.onnx",
    "https://hub.example/x/y.onnx",
    len(DATA),
    hashlib.sha256(DATA).hexdigest(),
)


@pytest.fixture(autouse=True)
def no_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(models, "_PAUSE", 0.0)


def _web(*answers: httpx.Response, asked: list[str]) -> httpx.Client:
    left = list(answers)

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(str(request.url))
        return left.pop(0)

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_fetched_once(tmp_path: Path) -> None:
    asked: list[str] = []
    told: list[tuple[int, int]] = []
    web = _web(httpx.Response(503), httpx.Response(200, content=DATA), asked=asked)
    store = ModelStore(tmp_path, web)
    path = store.path(FILE, lambda there, total: told.append((there, total)))
    assert path.read_bytes() == DATA
    assert store.path(FILE) == path
    assert asked == [FILE.url] * 2
    assert told


@pytest.mark.parametrize("data", [b"model" * 999, DATA + b"x", b"MODEL" * 1000])
def test_another_file_is_not_taken(tmp_path: Path, data: bytes) -> None:
    answers = [httpx.Response(200, content=data) for _ in range(3)]
    store = ModelStore(tmp_path, _web(*answers, asked=[]))
    with pytest.raises(ModelError, match=r"m\.onnx"):
        store.path(FILE)
    assert list(tmp_path.iterdir()) == []


def test_a_mirror(tmp_path: Path) -> None:
    asked: list[str] = []
    web = _web(httpx.Response(200, content=DATA), asked=asked)
    ModelStore(tmp_path, web, "http://nas/models/").path(FILE)
    assert asked == ["http://nas/models/m.onnx"]


def test_half_of_the_processors() -> None:
    assert Settings(threads=0).processors() >= 1
    assert Settings(threads=1).processors() == 1
    assert Settings(threads=9999).processors() < 9999
