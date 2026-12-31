"""An Ownify folder, a user who answers, and a docker that only listens."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from collections.abc import Iterable
from pathlib import Path
from subprocess import CompletedProcess
from typing import Any
from unittest import mock

from installer import texts
from installer.compose import Compose
from installer.project import Project
from installer.setup import Setup
from installer.terminal import Terminal
from installer.web import Answer, UnreachableError

ROOT = Path(__file__).resolve().parents[2]
_FILES = (
    ".env.example",
    "backend/.env.example",
    "tg_bot/.env.example",
    "docker-compose.yml",
    "compose.collection.yml",
)


class Person:
    """Answers by a part of the question; everything else with Enter."""

    def __init__(self, answers: dict[str, Any]) -> None:
        self._answers = {
            key: list(value) if isinstance(value, (list, tuple)) else [value]
            for key, value in answers.items()
        }
        self.asked: list[str] = []
        self.seen: list[str] = []

    def answer(self, question: str) -> str:
        self.asked.append(question)
        for part, answers in self._answers.items():
            if part in question or (question.startswith("Number") and self._last(part)):
                return answers.pop(0) if len(answers) > 1 else answers[0]
        return ""

    def _last(self, part: str) -> bool:
        """A list has its question above its lines."""
        lines = [line for line in self.seen if not line.startswith("  ")]
        return bool(lines) and part in lines[-1]

    def terminal(self) -> Terminal:
        return Terminal(self.answer, self.answer, self.seen.append, colour=False)

    @property
    def text(self) -> str:
        return "\n".join(self.seen)


class FakeDocker:
    """Remembers the commands; ``failing`` names those that fail."""

    def __init__(self) -> None:
        self.commands: list[str] = []
        self.failing: tuple[str, ...] = ()
        self.outputs: dict[str, str] = {"compose version": "2.40.3\n"}
        self.on_command: Any = None

    def __call__(self, command: list[str], **_: Any) -> CompletedProcess[str]:
        line = " ".join(command[1:])
        self.commands.append(line)
        if self.on_command is not None:
            self.on_command(line)
        code = int(any(part in line for part in self.failing))
        output = next((o for part, o in self.outputs.items() if part in line), "")
        return CompletedProcess(command, code, output, "")


class FakeWeb:
    """Answers by ``METHOD address``; what nobody planned is unreachable."""

    def __init__(self, answers: dict[str, Any] | None = None) -> None:
        self.answers = answers or {}
        self.calls: list[tuple[str, Any]] = []

    def __call__(self, base: str = "", *_: Any, **__: Any) -> _Site:
        return _Site(self, base.rstrip("/"))

    def called(self, part: str) -> list[Any]:
        return [body for line, body in self.calls if part in line]


class _Site:
    def __init__(self, web: FakeWeb, base: str) -> None:
        self._web = web
        self._base = base

    def call(self, method: str, path: str, *, body: Any = None, **more: Any) -> Answer:
        line = f"{method} {self._base}{path}"
        self._web.calls.append((line, body if body is not None else more.get("form")))
        for part, planned in self._web.answers.items():
            if part in line:
                if isinstance(planned, list):
                    planned = planned.pop(0) if len(planned) > 1 else planned[0]
                status, content = (
                    planned if isinstance(planned, tuple) else (200, planned)
                )
                if isinstance(content, str):
                    return Answer(status, content.encode())
                return Answer(status, json.dumps(content).encode())
        raise UnreachableError("nobody there")

    def get(self, path: str, **more: Any) -> Answer:
        return self.call("GET", path, **more)

    def post(self, path: str, body: Any = None, **more: Any) -> Answer:
        return self.call("POST", path, body=body, **more)

    def put(self, path: str, body: Any = None, **more: Any) -> Answer:
        return self.call("PUT", path, body=body, **more)

    def wait(self, path: str, *_: Any) -> bool:
        try:
            return self.get(path).status < 500
        except UnreachableError:
            return False


class WizardCase(unittest.TestCase):
    """A folder with the templates, and the modules named in ``modules``."""

    modules: Iterable[str] = ()

    def setUp(self) -> None:
        texts.use("en")
        there = mock.patch.object(Compose, "installed", return_value=True)
        there.start()
        self.addCleanup(there.stop)
        # a place whose real name is known: the wizard resolves paths
        self.folder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        for name in _FILES:
            (self.folder / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, self.folder / name)
        for name in self.modules:
            target = self.folder / "extensions" / name
            target.mkdir(parents=True)
            for source in (ROOT / "extensions" / name).glob("installer*.py"):
                shutil.copy(source, target)
        self.docker = FakeDocker()
        self.site = FakeWeb()

    def project(self) -> Project:
        return Project(self.folder)

    def setup_with(self, answers: dict[str, Any] | None = None) -> tuple[Setup, Person]:
        person = Person(answers or {})
        compose = Compose(self.folder, self.docker)
        made = Setup(person.terminal(), self.project(), compose, self.site)
        return made, person
