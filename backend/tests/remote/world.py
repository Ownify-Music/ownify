"""The remote services around a fake container and a database on disk."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.notification_contract import check_payload
from tests.remote.remote_fake import RemoteFake

from app.api.deps import verify_internal_token, verify_tma_user
from app.api.v1.router import router as v1_router
from app.core.errors import ExternalServiceError
from app.core.problems import register_problem_handlers
from app.core.tma_auth import TmaUser
from app.db import repository
from app.db.base import Base
from app.library.album_quality import AlbumQualityIndex
from app.library.service import LibraryService
from app.remote.actions import ActionService
from app.remote.settings import RemoteSettings
from app.remote.targets import TargetResolver

USER = 1
MUSIC = "/data/music"


def _today() -> str:
    return datetime.now(UTC).isoformat()


class FakeNavidrome:
    """One album of two songs."""

    def __init__(self) -> None:
        self.down = False

    def _check(self) -> None:
        if self.down:
            raise ExternalServiceError("navidrome is down")

    async def get_album(self, album_id: str) -> dict[str, Any]:
        self._check()
        if album_id != "al-1":
            raise ExternalServiceError("no", details={"subsonic_code": 70})
        return {
            "id": "al-1",
            "name": "Night",
            "artist": "Kino",
            "year": 1986,
            "genre": "Rock",
            "song": [self._song(1), self._song(2)],
        }

    async def get_song(self, song_id: str) -> dict[str, Any]:
        self._check()
        if song_id not in ("s1", "s2"):
            raise ExternalServiceError("no", details={"subsonic_code": 70})
        return self._song(int(song_id[1]))

    async def get_album_list(self, _type: str, _size: int, _offset: int) -> Any:
        self._check()
        return {"album": [{"id": "al-1", "played": _today()}]}

    async def search3(self, query: str) -> dict[str, Any]:
        self._check()
        return {"song": [self._song(n) for n in (1, 2) if query.endswith(str(n))]}

    @staticmethod
    def _song(number: int) -> dict[str, Any]:
        return {
            "played": _today(),
            "playCount": number,
            "id": f"s{number}",
            "title": f"Song {number}",
            "track": number,
            "artist": "Kino",
            "album": "Night",
            "albumId": "al-1",
        }


class Notifier:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def notify(self, **envelope: Any) -> bool:
        check_payload(envelope["notification_type"], envelope["payload"])
        self.sent.append(envelope)
        return True


class World:
    """Everything an action passes on its way."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self.factory = factory
        self.fake = RemoteFake()
        self.navidrome = FakeNavidrome()
        self.notifier = Notifier()
        self.locale = "ru"
        self.now = datetime.now(UTC)
        self.settings = RemoteSettings(factory)
        self.library = LibraryService(
            self.navidrome,  # type: ignore[arg-type]
            AlbumQualityIndex(factory),
        )

    @classmethod
    async def create(cls, tmp_path: Path) -> World:
        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'remote.db'}")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        world = cls(async_sessionmaker(engine, expire_on_commit=False))
        world.engine = engine
        await world.restart()
        return world

    async def restart(self) -> None:
        """New services over the same database, as after a restart."""
        self.directory = await self.fake.directory()
        self.actions = ActionService(
            self.factory,
            self.directory,
            self.fake.client(),
            TargetResolver(self.factory, self.library, MUSIC),
            self.notifier,  # type: ignore[arg-type]
            locale_of=self._locale_of,
            settings_of=self.settings.values,
            clock=lambda: self.now,
        )

    async def _locale_of(self, _user: int) -> str:
        return self.locale

    async def request(self, telegram_user_id: int = USER, **fields: Any) -> str:
        """A finished request of the album with two files."""
        async with self.factory() as session:
            row = await repository.create_request(
                session,
                telegram_user_id=telegram_user_id,
                source_type="library",
                **fields,
            )
            await repository.update_request_resolution(
                session, row.id, artist_name="Kino", album_name="Night"
            )
            await repository.update_request_quality(
                session, row.id, "FLAC 16/44.1", False
            )
            await repository.upsert_tracks_from_webhook(
                session,
                row.id,
                [
                    {
                        "title": f"Song {number}",
                        "artist_name": "Kino",
                        "album_name": "Night",
                        "track_number": number,
                        "isrc": f"RU000000000{number}",
                        "file_path": f"{MUSIC}/Kino/Night/0{number}.flac",
                    }
                    for number in (2, 1)
                ],
            )
            return row.id

    def app(self) -> FastAPI:
        """The API with the services wired and the user signed in."""
        app = FastAPI()
        app.include_router(v1_router)
        register_problem_handlers(app)
        app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
            id=USER, first_name="A"
        )
        app.dependency_overrides[verify_internal_token] = lambda: None
        app.state.session_factory = self.factory
        app.state.remote_directory = self.directory
        app.state.remote_actions = self.actions
        app.state.library_service = self.library
        app.state.navidrome_client = self.navidrome
        return app
