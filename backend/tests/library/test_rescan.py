"""When Navidrome is asked to scan."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from app.core.errors import ExternalServiceError
from app.library.rescan import LibraryRescan


class _Navidrome:
    def __init__(self) -> None:
        self.scan_trigger_enabled = True
        self.scans: list[float] = []
        self.scanning = False
        self.down = False
        self.time: _Time | None = None

    async def start_scan(self) -> bool:
        assert self.time is not None
        self.scans.append(self.time.now)
        return not self.down

    async def get_scan_status(self) -> dict[str, Any]:
        if self.down:
            raise ExternalServiceError("navidrome is away")
        return {"scanning": self.scanning, "count": 0}


class _Time:
    """A clock that moves only by :meth:`pass_`."""

    def __init__(self) -> None:
        self.now = 100.0
        self._sleepers: list[tuple[float, asyncio.Event]] = []

    async def sleep(self, seconds: float) -> None:
        woken = asyncio.Event()
        self._sleepers.append((self.now + seconds, woken))
        await woken.wait()

    async def pass_(self, seconds: float) -> None:
        # a task that was just made has to fall asleep first
        await asyncio.sleep(0)
        for _ in range(int(seconds)):
            self.now += 1
            for due, woken in self._sleepers:
                if due <= self.now:
                    woken.set()
            for _ in range(5):
                await asyncio.sleep(0)


@pytest.fixture
def time_() -> _Time:
    return _Time()


@pytest.fixture
def navidrome(time_: _Time) -> _Navidrome:
    player = _Navidrome()
    player.time = time_
    return player


@pytest.fixture
def rescan(navidrome: _Navidrome, time_: _Time) -> LibraryRescan:
    return LibraryRescan(
        navidrome,  # type: ignore[arg-type]
        60,
        clock=lambda: time_.now,
        sleep=time_.sleep,
    )


async def test_the_first_one_is_scanned_at_once(
    rescan: LibraryRescan, navidrome: _Navidrome
) -> None:
    await rescan.soon()

    assert navidrome.scans == [100]


async def test_what_follows_shares_one_scan_at_the_end_of_the_window(
    rescan: LibraryRescan, navidrome: _Navidrome, time_: _Time
) -> None:
    await rescan.soon()
    for _ in range(5):
        await time_.pass_(5)
        await rescan.soon()
    await time_.pass_(300)

    assert navidrome.scans == [100, 160]


async def test_a_long_import_scans_once_a_window(
    rescan: LibraryRescan, navidrome: _Navidrome, time_: _Time
) -> None:
    for _ in range(100):
        await rescan.soon()
        await time_.pass_(3)
    await time_.pass_(60)

    assert navidrome.scans[:3] == [100, 160, 220]
    assert len(navidrome.scans) <= 7


async def test_after_a_quiet_time_it_is_at_once_again(
    rescan: LibraryRescan, navidrome: _Navidrome, time_: _Time
) -> None:
    await rescan.soon()
    await time_.pass_(61)
    await rescan.soon()

    assert navidrome.scans == [100, 161]


async def test_now_does_not_wait_and_covers_what_was_due(
    rescan: LibraryRescan, navidrome: _Navidrome, time_: _Time
) -> None:
    await rescan.soon()
    await time_.pass_(5)
    await rescan.soon()
    assert await rescan.now()
    await time_.pass_(200)

    assert navidrome.scans == [100, 105]


async def test_a_running_scan_is_followed_by_one_more(
    rescan: LibraryRescan, navidrome: _Navidrome, time_: _Time
) -> None:
    navidrome.scanning = True
    assert await rescan.now()
    await time_.pass_(90)
    assert navidrome.scans == []

    navidrome.scanning = False
    await time_.pass_(10)

    assert len(navidrome.scans) == 1


async def test_a_change_during_the_last_scan_gets_its_own(
    rescan: LibraryRescan, navidrome: _Navidrome, time_: _Time
) -> None:
    await rescan.soon()
    await rescan.soon()
    await time_.pass_(61)
    await rescan.soon()
    await time_.pass_(61)

    assert navidrome.scans == [100, 160, 220]


async def test_without_a_window_every_call_scans(
    navidrome: _Navidrome, time_: _Time
) -> None:
    rescan = LibraryRescan(
        navidrome,  # type: ignore[arg-type]
        0,
        clock=lambda: time_.now,
        sleep=time_.sleep,
    )
    await rescan.soon()
    await rescan.soon()

    assert navidrome.scans == [100, 100]


async def test_a_player_that_is_away_is_not_an_error(
    rescan: LibraryRescan, navidrome: _Navidrome
) -> None:
    navidrome.down = True

    assert await rescan.now() is False


async def test_a_scan_that_is_due_is_asked_for_at_the_end(
    rescan: LibraryRescan, navidrome: _Navidrome
) -> None:
    await rescan.soon()
    await rescan.stop()
    assert len(navidrome.scans) == 1

    await rescan.soon()
    await rescan.stop()
    await rescan.stop()

    assert len(navidrome.scans) == 2


async def test_a_player_that_hangs_does_not_hold_up_the_end(
    rescan: LibraryRescan, navidrome: _Navidrome, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.library.rescan.STOP_SECONDS", 0.01)
    await rescan.soon()
    await rescan.soon()
    monkeypatch.setattr(navidrome, "start_scan", asyncio.Event().wait)

    await asyncio.wait_for(rescan.stop(), 1)


async def test_the_end_of_a_scan_is_told(time_: _Time) -> None:
    navidrome = _Navidrome()
    navidrome.time = time_
    rescan = LibraryRescan(navidrome, 10, clock=lambda: time_.now, sleep=time_.sleep)  # type: ignore[arg-type]
    told: list[float] = []
    rescan.on_scanned = lambda: told.append(time_.now - 100)
    await rescan.now()
    navidrome.scanning = True
    await time_.pass_(9)
    assert told == []
    navidrome.scanning = False
    await time_.pass_(5)
    assert told == [12]

    # a player that cannot be asked: the change is told at once
    navidrome.down = True
    await rescan.now()
    assert told == [12, 14]
    await rescan.stop()
