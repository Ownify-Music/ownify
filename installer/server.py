"""What the containers have to know about this computer."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from installer.setup import Setup
from installer.texts import language, t

_FREE_GB = 5


def time_zone(root: Path = Path("/")) -> str:
    """The zone of this computer, ``UTC`` when it does not say."""
    named = os.environ.get("TZ", "")
    if re.fullmatch(r"[A-Za-z_]+(/[A-Za-z0-9_+-]+)+", named):
        return named
    try:
        written = (root / "etc/timezone").read_text(encoding="utf-8").strip()
        if written:
            return written
    except OSError:
        pass
    try:
        target = os.readlink(root / "etc/localtime").replace("\\", "/")
    except (OSError, ValueError):
        return "UTC"
    return target.partition("zoneinfo/")[2] or "UTC"


def owner() -> tuple[int, int] | None:
    """Who the files of Ownify belong to; ``None`` where there are no such ids."""
    if not hasattr(os, "getuid"):
        return None
    if os.getuid() != 0:
        return os.getuid(), os.getgid()
    # root started it for somebody
    person = int(os.environ.get("SUDO_UID") or 0)
    return (person, int(os.environ.get("SUDO_GID") or person)) if person else None


def _check_zone(zone: str) -> str | None:
    if re.fullmatch(r"UTC|[A-Za-z_]+(/[A-Za-z0-9_+-]+)+", zone):
        return None
    return t("A time zone looks like Europe/Berlin.")


def ask(setup: Setup) -> None:
    """Owner, time zone and the secret between the containers."""
    terminal, project = setup.terminal, setup.project
    root = project.root
    terminal.heading(t("This server"))
    if project.is_new:
        ids = owner()
        if ids is not None:
            root.set("PUID", str(ids[0]))
            root.set("PGID", str(ids[1]))
        project.backend.set("INTERFACE_DEFAULT_LANGUAGE", language())
    zone = time_zone() if project.is_new else root.get("TZ")
    root.set("TZ", terminal.ask(t("Time zone"), zone, check=_check_zone, required=True))
    project.generate(root, "BACKEND_INTERNAL_TOKEN")
    free = shutil.disk_usage(project.folder).free / 1024**3
    if free < _FREE_GB:
        terminal.warn(t("Only {free} GB are free on this disk.", free=round(free, 1)))
