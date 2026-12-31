"""Commands of the backend for the terminal of the server.

``… -m app.cli device-code TELEGRAM_USER_ID`` prints a code that signs a
browser or a program in, for a server whose bot cannot be reached.

``docker compose exec backend python -m app.cli import [FOLDER]`` imports a
folder into the library. The work is done by the running backend: this is a
client of its internal API, so the queue, the limits and the report are the
same as those of the Mini App. It first tells what would happen, asks about
songs the library has another file of, and then shows the progress.

Exit codes: ``0`` everything is in the library, ``3`` some files were left
out, ``1`` the import failed or stopped, ``2`` it could not be started,
``130`` stopped with Ctrl+C.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Callable, Sequence
from typing import Any

import httpx
from rich.console import Console
from rich.markup import escape
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn
from rich.prompt import Confirm, Prompt
from rich.table import Table

from app.config import get_settings

_API = "http://127.0.0.1:8000/api/v1"
_IMPORT = "/library/import"
_POLL_SECONDS = 0.5
OK, FAILED, REFUSED, LEFT_OUT, INTERRUPTED = 0, 1, 2, 3, 130

_REASONS = {
    "conflict": "the library has another file of this song",
    "unknown": "nothing tells what this is",
    "unreadable": "not an audio file, or a broken one",
    "not_replaced": "a file of this format cannot replace another one",
    "failed": "an error; the backend's log tells more",
}
_STATES = {
    "cancelled": "The import was stopped.",
    "disk_full": "The import stopped: the disk is almost full.",
    "failed": "The import failed; the backend's log tells more.",
}
_ANSWERS = {"s": "skip", "o": "replace", "r": "keep_both"}


class RefusedError(Exception):
    """The backend does not start this import, or does not answer."""


class Backend:
    """The internal API of the running backend."""

    def __init__(self, client: httpx.Client, token: str) -> None:
        self._client = client
        self._headers = {"X-Internal-Token": token}

    def status(self) -> dict[str, Any]:
        return self._call("GET", _IMPORT)

    def start(self, options: dict[str, Any]) -> dict[str, Any]:
        return self._call("POST", _IMPORT, options)

    def stop(self) -> dict[str, Any]:
        return self._call("DELETE", _IMPORT)

    def device_code(self, telegram_user_id: int) -> dict[str, Any]:
        return self._call(
            "POST", "/devices/codes", {"telegram_user_id": telegram_user_id}
        )

    def _call(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        try:
            response = self._client.request(
                method, f"{_API}{path}", headers=self._headers, json=body
            )
            answer = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise RefusedError(f"the backend does not answer: {error}") from error
        if response.status_code >= 400:
            raise RefusedError(str(answer.get("detail") or response.status_code))
        return answer


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("import", help="import a folder into the library")
    one.add_argument("folder", nargs="?", help="as the container sees it (IMPORT_DIR)")
    way = one.add_mutually_exclusive_group()
    for strategy, text in (
        ("hardlink", "link the files, or copy them to another disk"),
        ("copy", "copy the files"),
        ("move", "take the files out of the folder"),
    ):
        way.add_argument(
            f"--{strategy}",
            dest="strategy",
            action="store_const",
            const=strategy,
            help=text,
        )
    one.add_argument("--dry-run", action="store_true", help="only tell what would be")
    one.add_argument("--yes", action="store_true", help="ask nothing")
    one.add_argument(
        "--on-conflict",
        choices=("ask", "skip", "overwrite", "rename"),
        default="ask",
        help="when the library has another file of a song (--yes: skip)",
    )
    one.add_argument("--again", action="store_true", help="also what was imported once")
    one.add_argument("--translate", action="store_true", help="translate the lyrics")
    one.add_argument("--workers", type=int, default=4, help="files at a time (1-16)")
    one.add_argument("--format", choices=("text", "json"), default="text")
    code = commands.add_parser(
        "device-code", help="a code that signs a browser or a program in"
    )
    code.add_argument("telegram_user_id", type=int, help="for whom")
    return parser


class ImportCommand:
    """One ``import`` on the terminal; with ``json`` it asks and shows nothing."""

    def __init__(
        self,
        backend: Backend,
        args: argparse.Namespace,
        console: Console,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._backend = backend
        self._args = args
        self._console = console
        self._sleep = sleep
        self._json = args.format == "json"
        self._asks = not (args.yes or self._json) and console.is_interactive

    def run(self) -> int:
        """Do it; the exit code."""
        try:
            choices: dict[str, str] = {}
            if self._asks or self._args.dry_run:
                planned = self._import(dry_run=True)
                self._show(planned)
                if self._args.dry_run or planned["state"] != "finished":
                    return _exit_code(planned)
                choices = self._ask(planned)
                if not self._goes_on(planned, choices):
                    return OK
            report = self._import(dry_run=False, choices=choices)
        except RefusedError as error:
            Console(stderr=True).print(f"[red]{escape(str(error))}[/]")
            return REFUSED
        except KeyboardInterrupt:
            self._backend.stop()
            self._console.print("Stopping after the album it works on.")
            return INTERRUPTED
        self._show(report)
        return _exit_code(report)

    # ─── Asking ───────────────────────────────────────────────────────────────

    def _ask(self, planned: dict[str, Any]) -> dict[str, str]:
        """What to do with each song the library has another file of."""
        conflicts = [f for f in planned["left"] if f["outcome"] == "conflict"]
        choices: dict[str, str] = {}
        if self._args.on_conflict != "ask":
            return choices
        for number, file in enumerate(conflicts):
            self._console.print(
                f"\n{escape(file['path'])}\n  the library has {escape(file['existing'])}"
            )
            answer = Prompt.ask(
                "  \\[s]kip, \\[o]verwrite, \\[r]ename; capital: all that follow",
                choices=[*_ANSWERS, *(key.upper() for key in _ANSWERS)],
                default="s",
                show_choices=False,
                console=self._console,
            )
            action = _ANSWERS[answer.lower()]
            follow = conflicts[number:] if answer.isupper() else [file]
            choices.update({one["path"]: action for one in follow})
            if answer.isupper():
                break
        return {path: action for path, action in choices.items() if action != "skip"}

    def _goes_on(self, planned: dict[str, Any], choices: dict[str, str]) -> bool:
        counts = planned["counts"]
        if not (counts.get("imported") or counts.get("replaced") or choices):
            return False
        return Confirm.ask("Import?", default=True, console=self._console)

    # ─── The import ───────────────────────────────────────────────────────────

    def _import(
        self, *, dry_run: bool, choices: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """Start an import and wait until it is over."""
        general = {"overwrite": "replace", "rename": "keep_both"}
        started = self._backend.start(
            {
                "folder": self._folder(),
                "dry_run": dry_run,
                "strategy": self._args.strategy,
                "translate": self._args.translate or None,
                "on_conflict": general.get(self._args.on_conflict, "skip"),
                "choices": choices or {},
                "again": self._args.again,
                "workers": self._args.workers,
            }
        )
        own = started["report"]["id"]
        with Progress(
            TextColumn("{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            console=self._console,
            transient=True,
            disable=self._json,
        ) as progress:
            task = progress.add_task("Looking" if dry_run else "Importing", total=None)
            while True:
                report = self._backend.status()["report"]
                if report is None or report["id"] != own:
                    raise RefusedError("the backend was restarted meanwhile")
                if report["finished_at"] is not None:
                    return report
                progress.update(
                    task,
                    completed=report["files_done"],
                    total=report["files_total"] or None,
                )
                self._sleep(_POLL_SECONDS)

    def _folder(self) -> str | None:
        folder = self._args.folder
        return os.path.abspath(folder) if folder else None

    # ─── Telling ──────────────────────────────────────────────────────────────

    def _show(self, report: dict[str, Any]) -> None:
        if self._json:
            sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
            return
        console, counts = self._console, report["counts"]
        if report["albums"]:
            table = Table("Artist", "Album or track", "Tracks", box=None)
            for album in report["albums"]:
                name = album["album_name"] or album["title"] or ""
                table.add_row(
                    escape(album["artist_name"]), escape(name), str(album["tracks"])
                )
            console.print(table)
        for file in report["left"]:
            reason = _REASONS.get(file["outcome"], file["outcome"])
            console.print(f"[yellow]left out[/] {escape(file['path'])}: {reason}")
        added = counts.get("imported", 0) + counts.get("replaced", 0)
        would = "would be added" if report["dry_run"] else "added"
        console.print(
            f"Tracks {would}: {added}. In the library already: "
            f"{counts.get('present', 0)}. Left out: {report['left_total']}."
        )
        if report["settling"]:
            console.print(f"Still being copied: {report['settling']} files.")
        if report["recognition_failed"]:
            console.print("Recognition by sound failed: check the ACOUSTID_… keys.")
        if report["state"] in _STATES:
            console.print(f"[red]{_STATES[report['state']]}[/]")


def _exit_code(report: dict[str, Any]) -> int:
    if report["state"] != "finished":
        return FAILED
    return LEFT_OUT if report["left_total"] else OK


def _device_code(backend: Backend, telegram_user_id: int, console: Console) -> int:
    try:
        code = backend.device_code(telegram_user_id)["code"]
    except RefusedError as error:
        Console(stderr=True).print(f"[red]{escape(str(error))}[/]")
        return REFUSED
    console.print(f"{code}  (works once, within ten minutes)")
    return OK


def main(argv: Sequence[str] | None = None) -> int:
    """Run a command; the exit code."""
    args = _parser().parse_args(argv)
    with httpx.Client(timeout=30.0) as client:
        backend = Backend(client, get_settings().backend_internal_token)
        if args.command == "device-code":
            return _device_code(backend, args.telegram_user_id, Console())
        return ImportCommand(backend, args, Console()).run()


if __name__ == "__main__":
    sys.exit(main())
