"""Fixtures of the remote extension tests."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from tests.remote.world import World


@pytest.fixture
async def world(tmp_path: Path) -> AsyncIterator[World]:
    """The services; what the container was sent must fit the contract."""
    created = await World.create(tmp_path)
    yield created
    assert created.fake.problems == []
    await created.engine.dispose()
