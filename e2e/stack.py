"""The stack of an edition: built, started, broken and removed by the driver."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = "core"
TOKEN = "e2e-internal-token"
BOT_TOKEN = "1000001:end-to-end-tests-only"
OWNER = 501
FRIEND = 502
STRANGER = 503

_SERVICES = ("stand-in", "backend", "navidrome", "tg_bot", "mini_app", "gateway")


@dataclass
class Stack:
    """``docker compose`` of one edition, away from any installation.

    ``edition`` is ``core`` or the name of a module with ``tests/e2e/``.
    """

    edition: str = CORE
    _nothing: str = field(default_factory=lambda: tempfile.mkdtemp(prefix="e2e-"))

    def __post_init__(self) -> None:
        (Path(self._nothing) / "empty.env").touch()
        (Path(self._nothing) / "modules").mkdir()

    @property
    def module(self) -> Path | None:
        return None if self.edition == CORE else ROOT / "extensions" / self.edition

    @property
    def first_port(self) -> int:
        """Both editions can run side by side."""
        return 18000 if self.module is None else 18100

    def port(self, service: str) -> int:
        names = ("backend", "stand-in", "navidrome", "gateway")
        return self.first_port + names.index(service)

    # ─── Compose ──────────────────────────────────────────────────────────

    @property
    def _files(self) -> list[Path]:
        files = [ROOT / "docker-compose.yml"]
        if self.module is not None:
            files.append(self.module / "compose.yml")
        files.append(ROOT / "e2e" / "compose.yml")
        if self.module is not None:
            files.append(self.module / "tests" / "e2e" / "compose.yml")
        return files

    @property
    def _environment(self) -> dict[str, str]:
        """The shell's variables without those an installation may have set."""
        base = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith(("COMPOSE_", "OWNIFY_", "TELEGRAM_"))
        }
        empty = Path(self._nothing) / "modules"
        modules = empty if self.module is None else ROOT / "extensions"
        return {
            **base,
            "COMPOSE_PROFILES": "",
            # Compose 2.38 does not let bake use the network of the host
            "COMPOSE_BAKE": "false",
            "E2E_EDITION": self.edition,
            "E2E_MODULES": str(modules),
            "E2E_BACKEND_PORT": str(self.port("backend")),
            "E2E_STAND_IN_PORT": str(self.port("stand-in")),
            "E2E_NAVIDROME_PORT": str(self.port("navidrome")),
            "GATEWAY_PORT": str(self.port("gateway")),
            "ENABLED_EXTENSIONS": "" if self.module is None else self.edition,
            "TELEGRAM_BOT_TOKEN": BOT_TOKEN,
            "TELEGRAM_ALLOWED_USER_IDS": f"{OWNER},{FRIEND}",
            "TELEGRAM_ADMIN_USER_IDS": str(OWNER),
            "BACKEND_INTERNAL_TOKEN": TOKEN,
            "DATABASE_URL": "",
            "PUID": "1000",
            "PGID": "1000",
            "TZ": "UTC",
        }

    @property
    def project(self) -> str:
        return f"ownify-e2e-{self.edition}"

    def compose(self, *args: str, capture: bool = False) -> str:
        """Run ``docker compose``; raises with its own words when it fails."""
        command = ["docker", "compose", "-p", self.project]
        # the root .env belongs to an installation
        command += ["--env-file", str(Path(self._nothing) / "empty.env")]
        for file in self._files:
            command += ["-f", str(file)]
        done = subprocess.run(
            [*command, *args],
            cwd=ROOT,
            env=self._environment,
            check=False,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
        )
        if done.returncode:
            said = f"{done.stdout or ''}\n{done.stderr or ''}"
            raise RuntimeError(f"docker compose {' '.join(args)}\n{said}")
        return done.stdout or ""

    @property
    def services(self) -> tuple[str, ...]:
        if self.module is None:
            return _SERVICES
        listed = (self.module / "tests" / "e2e" / "services.txt").read_text("utf-8")
        return (*_SERVICES, *listed.split())

    # ─── Life ─────────────────────────────────────────────────────────────

    def build(self) -> None:
        self.compose(
            "build", "-q", *(s for s in self.services if s != "stand-in"), "browser"
        )

    def start(self) -> None:
        self.stop()
        self.compose("up", "-d", "--no-build", "--wait", *self.services, capture=True)

    def stop(self) -> None:
        self.compose("down", "-v", "--remove-orphans", capture=True)

    def close(self) -> None:
        shutil.rmtree(self._nothing, ignore_errors=True)

    def kill(self, *services: str) -> None:
        """What a power cut does."""
        self.compose("kill", *services, capture=True)
        # on a busy machine it returns before they are gone, and a start
        # would then leave alone what still seems to run
        running = ("ps", "--status", "running", "-q")
        while self.compose(*running, *services, capture=True).strip():
            time.sleep(0.2)

    def resume(self, *services: str) -> None:
        self.compose("up", "-d", "--no-build", "--wait", *services, capture=True)

    def logs(self, service: str) -> str:
        return self.compose(
            "logs", "--no-color", "--no-log-prefix", service, capture=True
        )
