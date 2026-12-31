"""``python -m app.cli import`` against a pretended backend."""

from __future__ import annotations

import io
import json
from typing import Any

import httpx
import pytest
from rich.console import Console

from app import cli
from app.cli import Backend, ImportCommand


def _report(**values: Any) -> dict[str, Any]:
    return {
        "id": "1", "state": "finished", "finished_at": 1.0, "dry_run": False,
        "files_total": 1, "files_done": 1, "settling": 0, "counts": {"imported": 1},
        "left_total": 0, "left": [], "recognition_failed": False,
        "albums": [{"artist_name": "A [b]", "album_name": "B", "title": None,
                    "tracks": 1}],
        **values,
    }  # fmt: skip


CONFLICTS = [
    {"path": f"{name}.flac", "outcome": "conflict", "existing": f"A/B/{name}.mp3"}
    for name in ("1", "2", "3")
]


class _Server:
    """Answers with the planned reports, one for each start."""

    def __init__(self, *reports: dict[str, Any]) -> None:
        self.reports = list(reports)
        self.starts: list[dict[str, Any]] = []
        self.stopped = False
        self.polls = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Internal-Token"] == "token"
        if request.method == "POST":
            self.starts.append(json.loads(request.content))
        self.stopped |= request.method == "DELETE"
        report = self.reports[len(self.starts) - 1]
        self.polls += request.method == "GET"
        if request.method == "GET" and self.polls % 2:
            report = {**report, "finished_at": None}
        return httpx.Response(200, json={"report": report})


def _run(
    server: Any, *argv: str, answers: str = "", interactive: bool = True
) -> tuple[int, str]:
    out = io.StringIO()
    console = Console(file=out, force_interactive=interactive, width=200)
    client = httpx.Client(transport=httpx.MockTransport(server))
    args = cli._parser().parse_args(["import", *argv])
    command = ImportCommand(Backend(client, "token"), args, console, lambda _: None)
    replies = iter(answers.split())
    console.input = lambda *_, **__: next(replies)  # type: ignore[method-assign]
    return command.run(), out.getvalue()


def test_it_tells_asks_and_imports() -> None:
    server = _Server(_report(dry_run=True), _report())
    code, out = _run(server, "/data/x", "--move", answers="y")
    assert code == cli.OK
    assert [start["dry_run"] for start in server.starts] == [True, False]
    assert server.starts[1]["folder"] == "/data/x"
    assert server.starts[1]["strategy"] == "move"
    assert "A [b]" in out
    assert "Tracks added: 1" in out


def test_a_no_imports_nothing() -> None:
    server = _Server(_report(dry_run=True))
    assert _run(server, answers="n")[0] == cli.OK
    assert len(server.starts) == 1
    assert server.starts[0]["folder"] is None


def test_conflicts_are_asked_about() -> None:
    planned = _report(dry_run=True, left=CONFLICTS, left_total=3)
    server = _Server(planned, _report())
    _run(server, answers="o s r y")
    assert server.starts[1]["choices"] == {"1.flac": "replace", "3.flac": "keep_both"}
    server = _Server(planned, _report())
    _run(server, answers="s O y")
    assert server.starts[1]["choices"] == {"2.flac": "replace", "3.flac": "replace"}


def test_nothing_new_asks_nothing() -> None:
    server = _Server(_report(dry_run=True, counts={}, albums=[]))
    assert _run(server)[0] == cli.OK


@pytest.mark.parametrize(
    ("values", "code"),
    [({}, 0), ({"left": CONFLICTS, "left_total": 3}, 3), ({"state": "disk_full"}, 1)],
)
def test_without_a_terminal_it_just_imports(values: dict[str, Any], code: int) -> None:
    server = _Server(_report(**values))
    assert _run(server, "--on-conflict=rename", interactive=False)[0] == code
    assert [start["on_conflict"] for start in server.starts] == ["keep_both"]


def test_json(capsys: pytest.CaptureFixture[str]) -> None:
    server = _Server(_report())
    code, out = _run(server, "--dry-run", "--format=json")
    assert (code, out, len(server.starts)) == (cli.OK, "", 1)
    assert json.loads(capsys.readouterr().out)["counts"] == {"imported": 1}


def test_a_refusal(capsys: pytest.CaptureFixture[str]) -> None:
    def busy(_: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json={"detail": "An import is already running"})

    assert _run(busy, "--yes")[0] == cli.REFUSED
    assert "already running" in capsys.readouterr().err


def test_ctrl_c_stops_the_import() -> None:
    server = _Server(_report())

    def interrupted(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            raise KeyboardInterrupt
        return server(request)

    assert _run(interrupted, "--yes")[0] == cli.INTERRUPTED
    assert server.stopped


def test_a_code_for_a_device(capsys: pytest.CaptureFixture[str]) -> None:
    def server(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/devices/codes"
        if json.loads(request.content)["telegram_user_id"] != 7:
            return httpx.Response(403, json={"detail": "User not allowed"})
        return httpx.Response(201, json={"code": "ABCD-2345", "expires_at": "…"})

    out = io.StringIO()
    backend = Backend(httpx.Client(transport=httpx.MockTransport(server)), "token")
    assert cli._device_code(backend, 7, Console(file=out)) == cli.OK
    assert out.getvalue().startswith("ABCD-2345 ")
    assert cli._device_code(backend, 8, Console(file=out)) == cli.REFUSED
    assert "User not allowed" in capsys.readouterr().err
