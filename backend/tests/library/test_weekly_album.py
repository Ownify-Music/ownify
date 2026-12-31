"""The album of the week: when it comes, which one, and to whom."""

from __future__ import annotations

import random
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.notification_contract import check_payload

from app.config import Settings
from app.core.errors import ExternalServiceError
from app.core.server_time import server_zone
from app.db import repository
from app.db.base import Base
from app.library.service import LibraryService
from app.library.weekly_album import WeeklyAlbumService, week_of

FRIDAY_18 = datetime(2026, 12, 25, 15, 0, tzinfo=UTC)  # 18:00 in Moscow


def _album(number: int, played: str | None = None, tracks: int = 10) -> dict[str, Any]:
    return {
        "id": f"al-{number}",
        "name": f"Album {number}",
        "artist": f"Artist {number}",
        "year": 1990 + number,
        "songCount": tracks,
        **({"played": played} if played else {}),
    }


class _Navidrome:
    def __init__(self, albums: list[dict[str, Any]]) -> None:
        self.albums = albums
        self.down = False

    def _check(self) -> None:
        if self.down:
            raise ExternalServiceError("down")

    async def get_album_list(self, _type: str, size: int, offset: int) -> Any:
        self._check()
        return {"album": self.albums[offset : offset + size]}

    async def get_album(self, album_id: str) -> dict[str, Any]:
        self._check()
        for album in self.albums:
            if album["id"] == album_id:
                return {**album, "song": []}
        raise ExternalServiceError("not found", details={"subsonic_code": 70})


class _Notifier:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.down = False

    async def notify(self, **envelope: Any) -> bool:
        if self.down:
            return False
        check_payload(envelope["notification_type"], envelope["payload"])
        self.sent.append(envelope)
        return True


class _UserSettings:
    def __init__(self) -> None:
        self.off: set[int] = set()

    async def effective(self, telegram_user_id: int) -> Any:
        return SimpleNamespace(
            values={"weekly_album": telegram_user_id not in self.off}
        )


class _World:
    """The service with everything around it, and a clock to set."""

    def __init__(self, factory: async_sessionmaker[AsyncSession], **env: Any) -> None:
        self.now = FRIDAY_18
        self.factory = factory
        self.navidrome = _Navidrome([_album(number) for number in range(12)])
        self.notifier = _Notifier()
        self.users = _UserSettings()
        self.service = self.restart(**env)

    def restart(self, **env: Any) -> WeeklyAlbumService:
        settings = Settings(
            _env_file=None,
            **{"TZ": "Europe/Moscow", "TELEGRAM_ALLOWED_USER_IDS": "1,2", **env},
        )
        self.service = WeeklyAlbumService(
            settings,
            self.factory,
            self.navidrome,  # type: ignore[arg-type]
            LibraryService(self.navidrome),  # type: ignore[arg-type]
            self.notifier,  # type: ignore[arg-type]
            self.users,
            clock=lambda: self.now,
            chooser=random.Random(7),
        )
        return self.service


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'weekly.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def world(factory: async_sessionmaker[AsyncSession]) -> _World:
    return _World(factory)


# ─── When ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("now", "due", "today"),
    [
        # the minute before, the hour itself, late the same day, after midnight
        ("2026-12-25T17:59+03:00", "2026-12-18T18:00+03:00", False),
        ("2026-12-25T18:00+03:00", "2026-12-25T18:00+03:00", True),
        ("2026-12-25T23:59+03:00", "2026-12-25T18:00+03:00", True),
        ("2026-12-26T00:00+03:00", "2026-12-25T18:00+03:00", False),
        # the day before in UTC, already Friday in Moscow
        ("2026-12-24T21:30+00:00", "2026-12-18T18:00+03:00", False),
    ],
)
def test_when_it_is_due(world: _World, now: str, due: str, today: bool) -> None:
    world.now = datetime.fromisoformat(now)

    assert world.service.last_due() == datetime.fromisoformat(due)
    assert world.service._is_due_today() is today


def test_weeks_across_the_end_of_a_year() -> None:
    assert week_of(datetime(2027, 1, 1)) == "2026-W53"
    assert week_of(datetime(2027, 1, 4)) == "2027-W01"
    assert week_of(datetime(2026, 12, 25)) == "2026-W52"


def test_daylight_saving_time(factory: async_sessionmaker[AsyncSession]) -> None:
    berlin = {"TZ": "Europe/Berlin", "WEEKLY_ALBUM_DAY": "Sun"}
    world = _World(factory, WEEKLY_ALBUM_HOUR=18, **berlin)
    # the clock goes forward on 29 March 2026: the week is an hour shorter
    world.now = datetime(2026, 3, 22, 17, 0, tzinfo=UTC)
    assert world.service._is_due_today()
    assert world.service._seconds_to_next() == (7 * 24 - 1) * 3600
    world.now += timedelta(days=7, hours=-1)
    assert world.service._is_due_today()

    # 02:00 does not exist that night: it comes right after the skip
    world = _World(factory, WEEKLY_ALBUM_HOUR=2, **berlin)
    world.now = datetime(2026, 3, 29, 0, 59, tzinfo=UTC)
    assert not world.service._is_due_today()
    world.now = datetime(2026, 3, 29, 1, 0, tzinfo=UTC)
    assert world.service._is_due_today()

    # and in October it exists twice: the first one counts
    world.now = datetime(2026, 10, 25, 0, 0, tzinfo=UTC)
    assert world.service._is_due_today()
    assert world.service._seconds_to_next() == 7 * 24 * 3600 + 3600


def test_an_unknown_time_zone_is_utc() -> None:
    assert [server_zone(name).key for name in ("Mars/Base", "", "../etc")] == [
        "UTC"
    ] * 3


# ─── What ─────────────────────────────────────────────────────────────────────


async def test_one_message_a_week_for_everybody_who_wants_it(world: _World) -> None:
    world.users.off = {2}

    assert await world.service.announce()
    # a restart later the same day
    world.now += timedelta(hours=3)
    assert await world.restart().announce()

    [message] = world.notifier.sent
    assert message["telegram_user_id"] == 1
    assert message["request_id"] == "weekly:2026-W52"
    shown = await world.service.current()
    assert shown is not None
    assert shown["name"] == message["payload"]["album_name"]
    assert shown["id"] == message["payload"]["album_id"]

    # shown until the next one, which is another album
    world.now = FRIDAY_18 + timedelta(days=6, hours=23)
    assert (await world.service.current() or {})["id"] == shown["id"]
    world.now = FRIDAY_18 + timedelta(days=7)
    assert await world.service.current() is None
    assert await world.service.announce()
    assert (await world.service.current() or {})["id"] != shown["id"]


async def test_a_bot_that_does_not_answer_is_tried_again(world: _World) -> None:
    world.notifier.down = True
    assert not await world.service.announce()
    chosen = await world.service.current()

    world.notifier.down = False
    assert await world.service.announce()
    assert [message["payload"]["album_id"] for message in world.notifier.sent] == [
        (chosen or {})["id"]
    ] * 2


async def test_nobody_wants_it(world: _World) -> None:
    world.users.off = {1, 2}
    assert await world.service.announce()
    # switched on later that day: no late message
    world.users.off = set()
    assert await world.service.announce()
    assert world.notifier.sent == []
    assert await world.service.current() is not None


async def test_a_small_library_has_none(world: _World) -> None:
    # singles do not count
    world.navidrome.albums = [_album(n, tracks=10 if n < 9 else 1) for n in range(20)]

    assert await world.service.announce()
    assert world.notifier.sent == []
    assert await world.service.current() is None


async def test_the_catalog_is_down(world: _World) -> None:
    world.navidrome.down = True
    with pytest.raises(ExternalServiceError):
        await world.service.announce()
    world.navidrome.down = False
    assert await world.service.announce()
    before = await world.service.current()

    # not a reason to replace the album
    world.navidrome.down = True
    with pytest.raises(ExternalServiceError):
        await world.service.current()
    world.navidrome.down = False
    assert await world.service.current() == before


async def test_a_renamed_file_and_a_deleted_album(world: _World) -> None:
    await world.service.announce()
    shown = await world.service.current() or {}

    # new tags, new id, the same names
    for album in world.navidrome.albums:
        if album["id"] == shown["id"]:
            album["id"] = "al-new"
    again = await world.service.current() or {}
    assert (again["id"], again["name"]) == ("al-new", shown["name"])

    world.navidrome.albums = [
        album for album in world.navidrome.albums if album["id"] != "al-new"
    ]
    replaced = await world.service.current() or {}
    assert replaced["name"] != shown["name"]
    assert await world.service.current() == replaced
    # without another message
    assert await world.service.announce()
    assert len(world.notifier.sent) == 2


async def test_forgotten_albums_come_more_often_and_none_comes_back_soon(
    world: _World,
) -> None:
    world.navidrome.albums = [
        _album(n, None if n < 50 else f"2026-12-{n % 28 + 1:02d}T10:00:00Z")
        for n in range(100)
    ]
    chosen = []
    for week in range(26):
        world.now = FRIDAY_18 + timedelta(weeks=week)
        await world.service.announce()
        chosen.append((await world.service.current() or {})["id"])

    assert len(set(chosen)) == 26
    never_played = sum(int(album.split("-")[1]) < 50 for album in chosen)
    assert 14 <= never_played < 26

    async with world.factory() as session:
        rows = await repository.list_weekly_albums(session, 3)
    assert [row.album_id for row in rows] == chosen[:-4:-1]


def test_switched_off_on_the_server(factory: async_sessionmaker[AsyncSession]) -> None:
    assert not _World(factory, WEEKLY_ALBUM_DAY="none").service.enabled
