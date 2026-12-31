"""Programmatic Alembic startup runner.

Alembic is the only schema path. The core's revisions live in
``alembic/versions`` on the branch ``core``; every extension with tables adds
its own version location and branch (``ExtensionRegistry.add_migrations``).
An extension that is installed but switched off keeps its branch known
(``dormant`` locations): a database that holds its revisions starts, and
its pending revisions wait until it is switched on — every upgrade goes to
the heads of the core and the enabled extensions only. On backend startup
this module dispatches exactly one action against the database —

- ``upgraded``: an ``alembic_version`` table exists → upgrade to the active
  heads (applies any pending revision of the core and enabled branches).
- ``moved``: the database still holds the single revision ``0014`` of the
  schema before the core and the extensions had branches of their own, and
  no extension moved it over before the migrations (an extension's
  before-migration hook does that for its tables) → its tables already hold
  the core's baseline, so it is stamped ``core_0001`` and upgraded. With a
  switched-off extension installed it is refused instead: that extension
  must move its data over first, so it is switched on for the first start.
- ``fresh``: an empty database → upgrade to the active heads.

Before any connection to SQLite the file's parent directory is created
(``ensure_database_directory``) — SQLite never creates directories, so a
fresh install would otherwise fail on its first connection.

A database with tables but no migration history, or with a revision no
branch knows, is REFUSED with a ``RuntimeError`` — stamping a lie would
silently corrupt the migration history. Alembic commands are synchronous
and are offloaded via ``asyncio.to_thread`` so the running event loop is
never blocked.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Iterable
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.address import sqlite_address

logger = logging.getLogger(__name__)

ALEMBIC_DIR = Path(__file__).resolve().parents[2] / "alembic"
CORE_VERSIONS = ALEMBIC_DIR / "versions"
CORE_BASELINE = "core_0001"
# the last revision of the schema before the core and the extensions split it
LEGACY_HEAD = "0014"


def alembic_config(database: str | URL, locations: Iterable[Path | str] = ()) -> Config:
    """An Alembic config for the core's revisions plus ``locations``.

    ``database`` is the path of an SQLite file or an address.
    """
    url = database if isinstance(database, URL) else sqlite_address(database)
    cfg = Config()
    cfg.set_main_option("script_location", str(ALEMBIC_DIR))
    cfg.set_main_option("path_separator", "os")
    cfg.set_main_option(
        "version_locations",
        os.pathsep.join([str(CORE_VERSIONS), *(str(path) for path in locations)]),
    )
    # a percent sign of an encoded password is no interpolation
    address = url.render_as_string(hide_password=False).replace("%", "%%")
    cfg.set_main_option("sqlalchemy.url", address)
    return cfg


async def _existing_tables(engine: AsyncEngine) -> set[str]:
    """Return the set of table names currently in the database."""
    async with engine.connect() as conn:
        return set(await conn.run_sync(lambda sync: inspect(sync).get_table_names()))


async def stored_revisions(engine: AsyncEngine) -> set[str]:
    """The revisions ``alembic_version`` holds (empty without the table)."""
    if "alembic_version" not in await _existing_tables(engine):
        return set()
    async with engine.connect() as conn:
        rows = await conn.execute(text("SELECT version_num FROM alembic_version"))
        return {row[0] for row in rows}


def ensure_database_directory(database_path: str) -> None:
    """Create the SQLite file's parent directory before the first connection.

    SQLite creates the database file but never its directory, so on a fresh
    install (no ``./data/backend`` yet) the first connection failed with
    "unable to open database file". In-memory and URI-style paths are left
    alone.

    Raises:
        RuntimeError: When the directory cannot be created or is not
            writable for the current user — typically ``./data`` owned by
            root on a Linux host while the container runs as ``PUID:PGID``.
            The message names the directory, the process uid:gid and the
            host-side fix.
    """
    if not database_path or database_path == ":memory:":
        return
    if database_path.startswith("file:"):
        return
    directory = Path(database_path).parent
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except PermissionError as error:
        raise RuntimeError(_directory_error(directory, "cannot be created")) from error
    if not os.access(directory, os.W_OK | os.X_OK):
        raise RuntimeError(_directory_error(directory, "is not writable"))


def _directory_error(directory: Path, problem: str) -> str:
    """Build an actionable message for an unusable database directory."""
    uid = os.getuid() if hasattr(os, "getuid") else "?"
    gid = os.getgid() if hasattr(os, "getgid") else "?"
    return (
        f"Database directory {directory} {problem} by uid:gid {uid}:{gid}. "
        "Create it on the host and hand it to PUID:PGID, e.g. "
        "`mkdir -p ./data/backend && sudo chown -R PUID:PGID ./data/backend`."
    )


def _unknown(cfg: Config, revisions: set[str]) -> list[str]:
    script = ScriptDirectory.from_config(cfg)
    known = {revision.revision for revision in script.walk_revisions()}
    return sorted(revisions - known)


def active_heads(cfg: Config, dormant: Iterable[Path | str] = ()) -> list[str]:
    """The heads to upgrade to: every head outside the ``dormant`` locations."""
    folders = [Path(path).resolve() for path in dormant]
    script = ScriptDirectory.from_config(cfg)
    heads = []
    for head in sorted(script.get_heads()):
        path = Path(script.get_revision(head).path).resolve()
        if not any(folder in path.parents for folder in folders):
            heads.append(head)
    return heads


def _upgrade(cfg: Config, heads: list[str]) -> None:
    for head in heads:
        command.upgrade(cfg, head)


async def run_startup_migrations(
    engine: AsyncEngine,
    database_path: str,
    locations: Iterable[Path | str] = (),
    dormant: Iterable[Path | str] = (),
) -> str:
    """Bring the active branches of the schema to their heads; return the action.

    One of ``"fresh"``, ``"moved"`` or ``"upgraded"``. ``locations`` are the
    enabled extensions' version locations, ``dormant`` those of extensions
    installed but switched off; ``database_path`` is the file of an SQLite
    engine. Raises ``RuntimeError`` for a database whose
    history cannot be trusted or a database directory the process cannot
    create or write.
    """
    database: str | URL = engine.url
    if engine.dialect.name == "sqlite":
        ensure_database_directory(database_path)
        database = database_path
    dormant = list(dormant)
    cfg = alembic_config(database, [*locations, *dormant])
    heads = active_heads(cfg, dormant)
    tables = await _existing_tables(engine)
    revisions = await stored_revisions(engine)

    if revisions == {LEGACY_HEAD}:
        if dormant:
            raise RuntimeError(
                f"database at revision {LEGACY_HEAD} with a switched-off "
                "extension installed — enable every installed extension for "
                "the first start so each moves its data over"
            )
        await asyncio.to_thread(command.stamp, cfg, CORE_BASELINE, purge=True)
        await asyncio.to_thread(_upgrade, cfg, heads)
        action = "moved"
    elif "alembic_version" in tables:
        unknown = _unknown(cfg, revisions)
        if unknown:
            raise RuntimeError(
                f"database revision(s) {', '.join(unknown)} unknown to this "
                "release — was it written by a newer one, or by a module that "
                "is not installed?"
            )
        await asyncio.to_thread(_upgrade, cfg, heads)
        action = "upgraded"
    elif "requests" in tables:
        raise RuntimeError(
            "database without migration history — start with a fresh ./data"
        )
    else:
        await asyncio.to_thread(_upgrade, cfg, heads)
        action = "fresh"

    logger.info("startup migrations: %s (database=%s)", action, database)
    return action
