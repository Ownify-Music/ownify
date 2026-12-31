"""The album of the week: one album of the library, the same for everybody.

Once a week, at ``WEEKLY_ALBUM_DAY`` / ``WEEKLY_ALBUM_HOUR`` of the server's
time zone, an album is chosen, preferably one nobody played for long, stored
under its ISO week and sent to every user who wants it. The home page of the
Mini App shows it until the next one. A backend that was down at that hour
catches up on the same day; a day missed altogether is not made up for.
"""

from __future__ import annotations

import asyncio
import logging
import random
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from typing import Any, Protocol

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.people import People
from app.config import Settings
from app.core.errors import ExternalServiceError
from app.core.navidrome_client import NavidromeClient, is_not_found
from app.core.server_time import server_zone
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.models import WeeklyAlbum
from app.library.album_quality import album_key
from app.library.catalog import TmaAlbum
from app.library.service import LibraryService
from app.user_settings.catalog import WEEKLY_ALBUM
from app.user_settings.service import EffectiveSettings

logger = logging.getLogger(__name__)

TASK = "library:weekly-album"
NOTIFICATION = "weekly_album"

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
# a library this small needs no reminder
MIN_ALBUMS = 10
# a single song is no album to come back to
MIN_TRACKS = 4
# an album comes back after half a year at the earliest
REST_WEEKS = 26
# how often the album comes from the half that was not played for longest
FORGOTTEN_SHARE = 0.75

# the clock is looked at again at least this often: it may be set meanwhile
TICK_SECONDS = 3600.0
# the catalog or the bot did not answer
RETRY_SECONDS = 300.0

_PAGE_SIZE = 500


class _UserSettings(Protocol):
    async def effective(self, telegram_user_id: int) -> EffectiveSettings: ...


@dataclass(frozen=True)
class _Candidate:
    id: str
    artist: str
    name: str
    # an ISO time; empty = never
    played: str


def week_of(moment: datetime) -> str:
    """The ISO week of a local moment ("2026-W53")."""
    year, week, _ = moment.isocalendar()
    return f"{year}-W{week:02d}"


class WeeklyAlbumService:
    """Chooses, remembers and announces the album of the week."""

    def __init__(
        self,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        navidrome: NavidromeClient,
        library: LibraryService,
        notifier: TgNotifier,
        user_settings: _UserSettings,
        *,
        people: People | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        chooser: random.Random | None = None,
    ) -> None:
        self._day = settings.weekly_album_day
        self._enabled = self._day != "none"
        self._hour = settings.weekly_album_hour
        self._zone = server_zone(settings.tz)
        self._people = people or People(settings)
        self._session_factory = session_factory
        self._navidrome = navidrome
        self._library = library
        self._notifier = notifier
        self._user_settings = user_settings
        self._clock = clock
        self._random = chooser or random.Random()
        # the schedule and the home page may both have to choose
        self._choosing = asyncio.Lock()

    @property
    def enabled(self) -> bool:
        return self._enabled

    # ─── When ─────────────────────────────────────────────────────────────────

    def last_due(self) -> datetime:
        """The latest moment an album was due, in the server's time zone.

        The hour is the one on the wall. One that the clock skips in spring
        comes right after the skip; one that it repeats counts the first time.
        """
        now = self._clock().astimezone(self._zone)
        days_since = (now.weekday() - WEEKDAYS.index(self._day)) % 7
        due = self._at(now, -days_since)
        return due if due.astimezone(UTC) <= now.astimezone(UTC) else self._at(due, -7)

    def _at(self, moment: datetime, days: int) -> datetime:
        date = moment.date() + timedelta(days=days)
        return datetime.combine(date, time(self._hour), tzinfo=self._zone)

    def _is_due_today(self) -> bool:
        return self.last_due().date() == self._clock().astimezone(self._zone).date()

    def _seconds_to_next(self) -> float:
        following = self._at(self.last_due(), 7).astimezone(UTC)
        return (following - self._clock().astimezone(UTC)).total_seconds()

    async def run(self) -> None:
        """Announce every week, for as long as the backend lives."""
        while True:
            done = True
            try:
                if self._is_due_today():
                    done = await self.announce()
            except Exception:  # noqa: BLE001 - the next try may work
                logger.warning("album of the week: not announced", exc_info=True)
                done = False
            wait = TICK_SECONDS if done else RETRY_SECONDS
            await asyncio.sleep(max(1.0, min(wait, self._seconds_to_next())))

    # ─── What ─────────────────────────────────────────────────────────────────

    async def announce(self) -> bool:
        """Choose and send this week's album unless it was; whether all is done."""
        week = week_of(self.last_due())
        async with self._choosing:
            row = await self._row(week) or await self._choose(week)
        if row is None or row.announced_at is not None:
            return True
        album = await self._read(row)
        if album is None:
            async with self._choosing:
                row = await self._choose(week)
            album = await self._read(row) if row is not None else None
            if row is None or album is None:
                return row is None
        if not await self._send(week, album):
            return False
        async with self._session_factory() as session:
            await repository.mark_weekly_album_announced(session, week)
        return True

    async def _send(self, week: str, album: TmaAlbum) -> bool:
        """Tell everybody who wants it; ``False`` when the bot did not answer."""
        payload = {
            "artist_name": album["artist"],
            "album_name": album["name"],
            "year": album["year"],
            "album_id": album["id"],
        }
        wanted = [user for user in self._people.everyone() if await self._wants(user)]
        sent = [
            await self._notifier.notify(
                telegram_user_id=user,
                notification_type=NOTIFICATION,
                request_id=f"weekly:{week}",
                payload=payload,
            )
            for user in wanted
        ]
        return any(sent) or not wanted

    async def _wants(self, telegram_user_id: int) -> bool:
        settings = await self._user_settings.effective(telegram_user_id)
        return bool(settings.values[WEEKLY_ALBUM])

    async def current(self) -> TmaAlbum | None:
        """The latest album of the week, or ``None`` when there is none.

        An album the library no longer has is replaced without a message.
        """
        if not self.enabled:
            return None
        week = week_of(self.last_due())
        row = await self._row(week)
        if row is None:
            return None
        album = await self._read(row)
        if album is not None:
            return album
        async with self._choosing:
            row = await self._choose(week)
        return await self._read(row) if row is not None else None

    async def _row(self, week: str) -> WeeklyAlbum | None:
        async with self._session_factory() as session:
            return await repository.get_weekly_album(session, week)

    async def _read(self, row: WeeklyAlbum) -> TmaAlbum | None:
        """The album as the library has it now; ``None`` when it is gone.

        Navidrome gives an album a new id when its tags change: then it is
        found by its names.
        """
        try:
            return await self._library.get_album(row.album_id)
        except ExternalServiceError as error:
            if not is_not_found(error):
                raise
        wanted = album_key(row.artist, row.album)
        for album in await self._albums():
            if album_key(album.artist, album.name) == wanted:
                await self._store(row.week, album)
                return await self._library.get_album(album.id)
        return None

    async def _store(self, week: str, album: _Candidate) -> WeeklyAlbum:
        async with self._session_factory() as session:
            return await repository.set_weekly_album(
                session,
                week,
                artist=album.artist,
                album=album.name,
                album_id=album.id,
            )

    async def _choose(self, week: str) -> WeeklyAlbum | None:
        albums = await self._albums()
        if len(albums) < MIN_ALBUMS:
            return None
        # half of a small library stays available at any time
        rest = min(REST_WEEKS, len(albums) // 2)
        async with self._session_factory() as session:
            recent = await repository.list_weekly_albums(session, rest)
        used = {album_key(row.artist, row.album) for row in recent}
        fresh = [
            album for album in albums if album_key(album.artist, album.name) not in used
        ]
        fresh.sort(key=lambda album: album.played)
        middle = (len(fresh) + 1) // 2
        forgotten, others = fresh[:middle], fresh[middle:]
        prefer = not others or self._random.random() < FORGOTTEN_SHARE
        chosen = self._random.choice(forgotten if prefer else others)
        logger.info("album of the week %s: %s — %s", week, chosen.artist, chosen.name)
        return await self._store(week, chosen)

    async def _albums(self) -> list[_Candidate]:
        """Every album of the library with names and more than a few tracks."""
        found: list[_Candidate] = []
        start = 0
        while True:
            page: list[dict[str, Any]] = (
                await self._navidrome.get_album_list(
                    "alphabeticalByName", _PAGE_SIZE, start
                )
            ).get("album") or []
            found.extend(
                _Candidate(
                    id=str(item["id"]),
                    artist=str(item["artist"]),
                    name=str(item["name"]),
                    played=str(item.get("played") or ""),
                )
                for item in page
                if item.get("id")
                and item.get("artist")
                and item.get("name")
                and int(item.get("songCount") or 0) >= MIN_TRACKS
            )
            if len(page) < _PAGE_SIZE:
                return found
            start += _PAGE_SIZE
