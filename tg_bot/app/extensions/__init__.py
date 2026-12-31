"""Extensions of the bot: finding the modules and loading their parts.

An extension is a module folder ``extensions/<name>/`` at the top of the
repository with a part for each service it extends; the bot's part is the
package ``extensions/<name>/tg_bot/``, imported as ``app.extensions.<name>``
(:mod:`app.extensions.folders`). Its module-level ``register(registry)``
adds the extension's contributions to a
:class:`~app.extensions.registry.BotRegistry`: routers (run before the
core's fallback for unknown messages), captions of request statuses, extra
card lines, notification renderers, ``/start`` and ``/help`` texts and
command menu entries. Its texts lie in ``extensions/<name>/locales/`` and are
read for the extensions that load (:mod:`app.core.texts`).
:func:`load_extensions` registers every module in name order; the core never
names an extension.

A minimal extension::

    # extensions/hello/tg_bot/__init__.py
    from aiogram import Router
    from aiogram.filters import Command

    router = Router(name="hello")


    @router.message(Command("hello"))
    async def on_hello(message):
        await message.answer("Hello!")


    def register(registry):
        registry.add_router(router)
        registry.add_help_lines(help=["hello-help-text"])

    # extensions/hello/locales/en/bot.ftl
    hello-help-text = /hello — say hello
"""

from __future__ import annotations

import importlib
import logging
import pkgutil
from collections.abc import Iterable
from pathlib import Path
from types import ModuleType

from app.core.texts import CatalogError, catalogs
from app.extensions.folders import (
    enabled_names,
    extensions_root,
    install_finder,
    module_names,
)
from app.extensions.registry import BotRegistry, ExtensionError

logger = logging.getLogger(__name__)

__all__ = ["BotRegistry", "ExtensionError", "load_extensions"]

# names of ENABLED_EXTENSIONS already reported as without a part
_WARNED: set[str] = set()

SERVICE_PART = "tg_bot"

install_finder(__name__, extensions_root(), SERVICE_PART)


def load_extensions(
    registry: BotRegistry | None = None,
    package: ModuleType | None = None,
    root: Path | None = None,
    enabled: Iterable[str] | None = None,
) -> BotRegistry:
    """Import every extension and let it register.

    Without arguments these are the module folders under
    ``OWNIFY_EXTENSIONS_DIR``; ``package`` (sub-packages of a package) and
    ``root`` (another folder of module folders) serve the tests. Only the
    extensions ``enabled`` names run — by default those of
    ``ENABLED_EXTENSIONS`` when the module folders are read; a test's
    ``package`` or ``root`` loads all of them unless ``enabled`` is given. A failing
    import or ``register`` stops with an :class:`ExtensionError` naming the
    extension: starting without part of the bot would hide the problem.
    """
    registry = registry if registry is not None else BotRegistry()
    if package is not None:
        names = [
            info.name for info in pkgutil.iter_modules(package.__path__) if info.ispkg
        ]
        prefix = package.__name__
        folder = None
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
    if folder is not None:
        _read_texts(folder, names)
    return registry


def _read_texts(folder: Path, names: list[str]) -> None:
    """Add the catalogs of the loaded extensions to the bot's texts."""
    try:
        catalogs().use_modules(
            {
                name: folder / name / "locales"
                for name in sorted(names)
                if (folder / name / "locales").is_dir()
            }
        )
    except CatalogError as error:
        raise ExtensionError(str(error)) from error


def _only_enabled(names: list[str], enabled: set[str]) -> list[str]:
    """The installed extensions that are switched on; the others logged once."""
    for name in sorted(enabled - set(names) - _WARNED):
        _WARNED.add(name)
        # not a mistake: many a module adds nothing here, and the backend
        # reports the names nobody knows
        logger.info("extension %r has no part for the bot", name)
    for name in sorted(set(names) - enabled):
        logger.info("extension %r is installed but not enabled", name)
    return [name for name in names if name in enabled]


def _register(registry: BotRegistry, prefix: str, name: str) -> None:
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
