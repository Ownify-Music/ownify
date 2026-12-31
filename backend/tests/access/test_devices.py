"""Codes and sessions of devices outside Telegram."""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.access.devices_world import World

from app.access.devices import (
    GUESSES_TOLD,
    GUESSING,
    MAX_DEVICES,
    SIGNED_IN,
    CodeInvalidError,
    TooManyDevicesError,
)
from app.access.people import People
from app.config import Settings
from app.db.models import Base

ANN, BOB, EVE = 7, 8, 99


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[Any]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'devices.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def world(factory: Any) -> AsyncIterator[World]:
    people = People(Settings(telegram_allowed_user_ids=f"{ANN},{BOB}"), factory)
    await people.load()
    world = World(factory, people)
    yield world
    await world.tasks.shutdown()


async def test_a_code_signs_one_device_in(world: World) -> None:
    code = await world.devices.new_code(ANN)
    assert len(code.code) == 9 and code.code[4] == "-"
    typed = f" {code.code.lower().replace('-', ' ')} "
    made = await world.devices.sign_in(typed, " Firefox \n on  Linux", "browser", "a")
    assert await world.user_of(made.token) == ANN
    with pytest.raises(CodeInvalidError):
        await world.devices.sign_in(code.code, "again", "browser", None)

    [device] = await world.devices.all_of(ANN)
    assert (device.name, device.kind) == ("Firefox on Linux", "browser")
    await asyncio.sleep(0)
    [message] = world.bot.messages
    assert message["notification_type"] == SIGNED_IN
    assert message["telegram_user_id"] == ANN
    assert message["payload"]["device_id"] == device.id == made.device_id


async def test_two_devices_cannot_share_a_code(world: World) -> None:
    code = (await world.devices.new_code(ANN)).code
    results = await asyncio.gather(
        *(world.devices.sign_in(code, str(n), "program", None) for n in range(5)),
        return_exceptions=True,
    )
    assert sum(isinstance(result, CodeInvalidError) for result in results) == 4
    assert len(await world.devices.all_of(ANN)) == 1


async def test_a_code_gets_old_and_is_replaced(world: World) -> None:
    old = await world.devices.new_code(ANN)
    new = await world.devices.new_code(ANN)
    other = await world.devices.new_code(BOB)
    with pytest.raises(CodeInvalidError):
        await world.devices.sign_in(old.code, "", "program", None)
    await world.devices.sign_in(new.code, "", "program", None)
    [device] = await world.devices.all_of(ANN)
    assert device.name == "program"
    world.clock.advance(minutes=11)
    with pytest.raises(CodeInvalidError):
        await world.devices.sign_in(other.code, "", "program", None)


async def test_the_list_is_full(world: World) -> None:
    for number in range(MAX_DEVICES):
        await world.token(ANN, str(number))
    code = (await world.devices.new_code(ANN)).code
    with pytest.raises(TooManyDevicesError):
        await world.devices.sign_in(code, "one more", "program", None)
    await world.devices.end((await world.devices.all_of(ANN))[0].id, ANN)
    # the code was not used up
    await world.devices.sign_in(code, "one more", "program", None)


async def test_only_the_owner_ends_a_device(world: World) -> None:
    token = await world.token(ANN)
    [device] = await world.devices.all_of(ANN)
    assert await world.devices.end(device.id, BOB) is False
    assert await world.user_of(token) == ANN
    assert await world.devices.end(device.id, ANN) is True
    assert await world.user_of(token) is None


async def test_an_unused_session_ends(world: World, factory: Any) -> None:
    used, unused = await world.token(ANN, "used"), await world.token(ANN, "unused")
    world.clock.advance(days=60)
    assert await world.user_of(used) == ANN
    world.clock.advance(days=60)
    assert await world.user_of(unused) is None
    assert await world.user_of(used) == ANN
    assert [row.name for row in await world.devices.all_of(ANN)] == ["used"]

    forever = World(factory, world.people, idle_days=0)
    forever.clock.now = world.clock.now
    forever.clock.advance(days=4000)
    assert await forever.user_of(used) == ANN
    await world.tasks.shutdown()


async def test_the_last_use_is_written_once_an_hour(world: World) -> None:
    token = await world.token(ANN)
    first = (await world.devices.all_of(ANN))[0].last_seen_at
    world.clock.advance(minutes=59)
    await world.devices.session_of(token, "192.0.2.9")
    assert (await world.devices.all_of(ANN))[0].last_seen_at == first
    world.clock.advance(minutes=1)
    await world.devices.session_of(token, "192.0.2.9")
    [device] = await world.devices.all_of(ANN)
    assert device.last_seen_at > first and device.last_address == "192.0.2.9"


async def test_who_is_removed_loses_the_devices_for_good(world: World) -> None:
    await world.people.accept((await world.people.invite(ANN)).token, EVE, "Eve", None)
    token = await world.token(EVE)
    code = (await world.devices.new_code(EVE)).code
    await world.people.remove(EVE)
    await world.people.accept((await world.people.invite(ANN)).token, EVE, "Eve", None)
    assert await world.user_of(token) is None
    with pytest.raises(CodeInvalidError):
        await world.devices.sign_in(code, "", "program", None)


async def test_guessing_is_told_once(world: World) -> None:
    async def guess(times: int) -> None:
        for _ in range(times):
            with pytest.raises(CodeInvalidError):
                await world.devices.sign_in("WRONG", "", "program", None)

    await guess(GUESSES_TOLD - 1)
    world.clock.advance(minutes=11)
    await guess(GUESSES_TOLD - 1)
    assert world.bot.messages == []
    await guess(2)
    await asyncio.sleep(0)
    [message] = world.bot.messages
    assert message["notification_type"] == GUESSING
    assert message["telegram_user_id"] == ANN


@pytest.mark.sqlite
async def test_nothing_secret_is_kept(
    world: World, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    code = (await world.devices.new_code(ANN)).code
    token = await world.token(BOB)
    connection = sqlite3.connect(tmp_path / "devices.db")
    kept = "\n".join(connection.iterdump()) + caplog.text
    connection.close()
    for secret in (code, code.replace("-", ""), token):
        assert secret not in kept
