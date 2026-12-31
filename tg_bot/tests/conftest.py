"""Shared fixtures for the bot test suite."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import ExitStack

import pytest
from aiogram import Dispatcher

from app.config import Settings
from app.core.factory import create_dispatcher
from app.core.texts import use_locale
from app.extensions import BotRegistry


@pytest.fixture
def locale() -> Iterator[Callable[[str], None]]:
    """``locale("ru")`` renders the rest of the test in Russian (default: English)."""
    with ExitStack() as stack:
        yield lambda name: stack.enter_context(use_locale(name))


@pytest.fixture
def make_dispatcher() -> Iterator[Callable[..., Dispatcher]]:
    """Build the production dispatcher; detach its routers afterwards.

    Without ``extensions`` it is the core alone (an empty registry); the
    modules' tests pass their registry.

    Feature routers are module-level singletons and aiogram allows a router
    to be attached to one parent only, so every test that builds a
    dispatcher must release the routers again for the next one.
    """
    built: list[Dispatcher] = []

    def _make(settings: Settings, extensions: BotRegistry | None = None) -> Dispatcher:
        registry = extensions if extensions is not None else BotRegistry()
        dispatcher = create_dispatcher(settings, registry)
        built.append(dispatcher)
        return dispatcher

    yield _make
    for dispatcher in built:
        for sub_router in dispatcher.sub_routers:
            sub_router._parent_router = None
