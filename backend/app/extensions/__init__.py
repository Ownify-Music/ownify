"""Extensions of the backend.

An extension is a module folder ``extensions/<name>/`` at the top of the
repository with a part for each service it extends; the backend's part is
the package ``extensions/<name>/backend/``, imported as
``app.extensions.<name>`` (:mod:`app.extensions.folders`). Its module-level
``register(registry)`` adds the extension's contributions to an
:class:`~app.extensions.registry.ExtensionRegistry`: API routers, settings,
request statuses, background tasks, startup and shutdown hooks, recovery,
migrations, lyrics sources, contract fragments, request view fields, health
checks and backup exclusions. :func:`load_extensions` registers every module
in name order; the core reads the registry while it builds the application
and never names an extension.

A minimal extension::

    # extensions/hello/backend/__init__.py
    from fastapi import APIRouter

    router = APIRouter()


    @router.get("/hello")
    async def hello() -> dict[str, str]:
        return {"hello": "world"}


    def register(registry):
        registry.add_router(router, prefix="/api/v1")
"""

from __future__ import annotations

import importlib
import logging
import pkgutil
from collections.abc import Iterable
from pathlib import Path
from types import ModuleType

from app.extensions.folders import (
    enabled_names,
    extensions_root,
    install_finder,
    is_container,
    module_names,
)
from app.extensions.registry import ExtensionError, ExtensionRegistry

logger = logging.getLogger(__name__)

__all__ = ["ExtensionError", "ExtensionRegistry", "load_extensions"]

# names of ENABLED_EXTENSIONS already reported as not installed
_WARNED: set[str] = set()

SERVICE_PART = "backend"

install_finder(__name__, extensions_root(), SERVICE_PART)


def load_extensions(
    registry: ExtensionRegistry | None = None,
    package: ModuleType | None = None,
    root: Path | None = None,
    enabled: Iterable[str] | None = None,
) -> ExtensionRegistry:
    """Import every extension and let it register.

    Without arguments these are the module folders under
    ``OWNIFY_EXTENSIONS_DIR``; ``package`` (sub-packages of a package) and
    ``root`` (another folder of module folders) serve the tests. Only the
    extensions ``enabled`` names run — by default those of
    ``ENABLED_EXTENSIONS`` when the module folders are read; a test's
    ``package`` or ``root`` loads all of them unless ``enabled`` is given. A failing
    import or ``register`` stops with an :class:`ExtensionError` naming the
    extension: starting without part of the application would hide the
    problem.
    """
    registry = registry if registry is not None else ExtensionRegistry()
    if package is not None:
        names = [
            info.name for info in pkgutil.iter_modules(package.__path__) if info.ispkg
        ]
        prefix = package.__name__
    else:
        folder = root if root is not None else extensions_root()
        if root is not None:
            install_finder(__name__, folder, SERVICE_PART)
        names = module_names(folder, SERVICE_PART)
        prefix = __name__
    if enabled is None and package is None and root is None:
        enabled = enabled_names()
    if enabled is not None:
        names = _only_enabled(names, set(enabled))
    for name in sorted(names):
        _register(registry, prefix, name)
    return registry


def _only_enabled(names: list[str], enabled: set[str]) -> list[str]:
    """The installed extensions that are switched on; unknown names logged once."""
    missing = {name for name in enabled - set(names) if not is_container(name)}
    for name in sorted(missing - _WARNED):
        _WARNED.add(name)
        logger.warning(
            "ENABLED_EXTENSIONS names %r, but no such extension is installed", name
        )
    for name in sorted(set(names) - enabled):
        logger.info("extension %r is installed but not enabled", name)
    return [name for name in names if name in enabled]


def _register(registry: ExtensionRegistry, prefix: str, name: str) -> None:
    try:
        module = importlib.import_module(f"{prefix}.{name}")
    except Exception as error:
        raise ExtensionError(f"extension {name!r} failed to import: {error}") from error
    register = getattr(module, "register", None)
    if not callable(register):
        raise ExtensionError(f"extension {name!r} has no register(registry) function")
    registry.begin(name)
    try:
        register(registry)
    except ExtensionError:
        raise
    except Exception as error:
        raise ExtensionError(
            f"extension {name!r} failed to register: {error}"
        ) from error
    logger.info("extension %r loaded", name)
