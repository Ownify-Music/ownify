"""docker compose, as the wizard needs it."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

# `docker compose` needs `additional_contexts` and optional env files
OLDEST = (2, 24, 0)

Run = Callable[..., "subprocess.CompletedProcess[str]"]


class ComposeError(Exception):
    """docker compose did not do it; the message is its own."""


class Compose:
    """``docker compose`` in the folder of Ownify."""

    def __init__(
        self,
        folder: Path,
        run: Run = subprocess.run,
        start: Callable[..., subprocess.Popen[str]] = subprocess.Popen,
    ) -> None:
        self._folder = folder
        self._run = run
        self._start = start

    @staticmethod
    def installed() -> bool:
        return shutil.which("docker") is not None

    def version(self) -> tuple[int, ...] | None:
        """The version of compose; ``None`` without it."""
        done = self._call(["version", "--short"], capture=True)
        match = re.search(r"(\d+)\.(\d+)\.(\d+)", done.stdout or "")
        if done.returncode != 0 or match is None:
            return None
        return tuple(int(part) for part in match.groups())

    def docker_answers(self) -> bool:
        """Whether the daemon runs and this user may use it."""
        done = self._run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            check=False,
        )
        return done.returncode == 0

    def _call(
        self, args: Sequence[str], *, capture: bool = False
    ) -> subprocess.CompletedProcess[str]:
        return self._run(
            ["docker", "compose", *args],
            cwd=self._folder,
            # what the shell exports would win over the files written here
            env=_environment(),
            capture_output=capture,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

    def do(self, *args: str) -> None:
        """Run it before the eyes of the user.

        Raises:
            ComposeError: it failed; it has said why.
        """
        if self._call(args).returncode != 0:
            raise ComposeError(f"docker compose {args[0]}")

    def attached(self, *args: str) -> int:
        """Run it with this terminal; its exit code."""
        return self._call(args).returncode

    def lines(self, *args: str) -> Iterator[str]:
        """What it writes, line by line while it runs."""
        with self._start(
            ["docker", "compose", *args],
            cwd=self._folder,
            env=_environment(),
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        ) as process:
            assert process.stdout is not None
            for line in process.stdout:
                yield line.rstrip()

    def output(self, *args: str) -> str:
        """What it writes.

        Raises:
            ComposeError: it failed.
        """
        done = self._call(args, capture=True)
        if done.returncode != 0:
            raise ComposeError((done.stderr or "").strip()[-500:])
        return done.stdout

    def running(self) -> list[str]:
        """The services that run."""
        try:
            return self.output("ps", "--services", "--status", "running").split()
        except ComposeError:
            return []


def _environment() -> dict[str, str]:
    ours = ("COMPOSE_FILE", "COMPOSE_PROFILES", "COMPOSE_PATH_SEPARATOR")
    kept = {name: value for name, value in os.environ.items() if name not in ours}
    # Compose 2.38 refuses to build with the network of the host through bake
    return {"COMPOSE_BAKE": "false", **kept}
