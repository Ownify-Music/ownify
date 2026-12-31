"""Running the extensions' contributions during the application's life."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from app.core.task_manager import TaskManager
from app.db.statuses import CORE_ORDER
from app.extensions.folders import extensions_root, module_names
from app.extensions.registry import ExtensionError, ExtensionRegistry

SERVICE_PART = "backend"

logger = logging.getLogger(__name__)


def request_statuses(registry: ExtensionRegistry) -> tuple[str, ...]:
    """Every request status in order: the core's with the extensions' inserted.

    Raises:
        ExtensionError: A contribution names an unknown status to insert
            before, or a status that already exists.
    """
    order = list(CORE_ORDER)
    for item in registry.statuses:
        if item.before not in order:
            raise ExtensionError(
                f"extension {item.owner!r}: no status {item.before!r} to insert before"
            )
        taken = [status for status in item.statuses if status in order]
        if taken:
            raise ExtensionError(
                f"extension {item.owner!r}: status {taken[0]!r} already exists"
            )
        at = order.index(item.before)
        order[at:at] = item.statuses
    return tuple(order)


def waiting_statuses(registry: ExtensionRegistry) -> tuple[str, ...]:
    """The extensions' statuses in which a request waits for the user."""
    return tuple(status for item in registry.statuses for status in item.waiting)


def dormant_migrations(
    registry: ExtensionRegistry, root: Path | None = None
) -> list[Path]:
    """Version locations of the installed extensions that are switched off.

    An extension keeps its revisions in ``backend/migrations/`` of its module
    folder; switched off, it is not imported, so its folder is found here.
    """
    root = root if root is not None else extensions_root()
    folders = (
        root / name / SERVICE_PART / "migrations"
        for name in module_names(root, SERVICE_PART)
        if name not in registry.names
    )
    return [folder for folder in folders if folder.is_dir()]


async def run_before_migrations(
    registry: ExtensionRegistry, engine: Any, database_path: str
) -> None:
    """Every hook that must see the database before the migrations."""
    for hook in registry.before_migrations:
        await hook(engine, database_path)


async def start_extensions(
    registry: ExtensionRegistry, state: Any, task_manager: TaskManager
) -> None:
    """Read the settings, run the startup hooks, then spawn the tasks."""
    registry.load_settings()
    for hook in registry.startup_hooks:
        await hook(state)
    for task in registry.tasks:
        await task_manager.spawn(
            task.name, task.factory(state), supervisor=task.supervisor
        )


async def stop_extensions(registry: ExtensionRegistry, state: Any) -> None:
    """Run the shutdown hooks in reverse order; one failing never stops the rest."""
    for hook in reversed(registry.shutdown_hooks):
        try:
            await hook(state)
        except Exception:
            logger.exception("extension shutdown hook failed")


async def extension_health(registry: ExtensionRegistry, state: Any) -> dict[str, bool]:
    """``{component: reachable}`` of every extension health check."""
    results: dict[str, bool] = {}
    for item in registry.health_checks:
        try:
            results[item.name] = bool(await item.check(state))
        except Exception:
            logger.warning("health check %r failed", item.name, exc_info=True)
            results[item.name] = False
    return results
