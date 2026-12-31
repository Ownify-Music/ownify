"""PostgreSQL: the migrations, the copy in both directions and the backup.

Runs with ``TEST_DATABASE_URL`` only; every test has a database of its own.
"""

from __future__ import annotations

import os
import sqlite3
import tarfile
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.backup import BackupService
from app.db.address import postgres_address, sqlite_address
from app.db.base import Base
from app.db.copy_database import (
    CopyError,
    copy_database,
    installed_locations,
    main,
)
from app.db.migrations import run_startup_migrations
from app.db.models import Request, Track, UserSettings
from app.db.serialization import store_json
from app.extensions import load_extensions
from app.extensions.folders import extensions_root, module_names

SERVER = os.environ.get("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not SERVER, reason="needs TEST_DATABASE_URL")

# more than 32 bits, as the ids of new accounts and of groups are
PERSON = 7_000_000_001
CHAT = -1_002_000_000_003


@pytest.fixture
def server() -> Iterator[URL]:
    """The address of an empty database."""
    name = f"test_{uuid.uuid4().hex}"
    address = postgres_address(SERVER)
    admin = create_engine(address, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {name}"))
    yield address.set(database=name)
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
    admin.dispose()


def _async_engine(url: URL):
    # the engine as the application makes it, whatever a test plugin replaced
    from sqlalchemy.ext.asyncio.engine import create_async_engine

    return create_async_engine(url)


async def _migrated_file(path: Path) -> None:
    engine = _async_engine(make_url(f"sqlite+aiosqlite:///{path}"))
    await run_startup_migrations(engine, str(path), installed_locations())
    await engine.dispose()
    file = create_engine(sqlite_address(str(path)), json_serializer=store_json)
    with Session(file) as session:
        session.add(
            Request(
                id="r1",
                telegram_user_id=PERSON,
                telegram_chat_id=CHAT,
                source_type="library",
                artist_name="Мещера",
                status="completed",
                wanted_tracks=["Жатва"],
                lossy=True,
            )
        )
        session.flush()
        session.add_all(
            [
                Track(id=7, request_id="r1", title="Жатва", lyrics_status="pending"),
                Track(id=9, request_id="r1", title="Два", lyrics_status="pending"),
            ]
        )
        session.add(UserSettings(telegram_user_id=PERSON, extension_settings={"a": 1}))
        session.commit()
    file.dispose()


def _check(session: Session) -> None:
    request = session.scalars(select(Request)).one()
    assert (request.telegram_user_id, request.telegram_chat_id) == (PERSON, CHAT)
    assert (request.artist_name, request.wanted_tracks) == ("Мещера", ["Жатва"])
    assert request.lossy is True
    assert [track.id for track in session.scalars(select(Track))] == [7, 9]
    assert session.get(UserSettings, PERSON).extension_settings == {"a": 1}


async def test_the_migrations_build_the_schema_of_the_models(server: URL) -> None:
    load_extensions(enabled=module_names(extensions_root(), "backend"))
    engine = _async_engine(server)
    locations = installed_locations()
    assert await run_startup_migrations(engine, "", locations) == "fresh"
    assert await run_startup_migrations(engine, "", locations) == "upgraded"
    await engine.dispose()

    sync = create_engine(server)
    with sync.connect() as connection:
        context = MigrationContext.configure(
            connection, opts={"compare_type": True, "compare_server_default": True}
        )
        assert compare_metadata(context, Base.metadata) == []
    sync.dispose()


async def test_a_file_goes_to_the_server_and_back(server: URL, tmp_path) -> None:
    file = tmp_path / "ownify.db"
    await _migrated_file(file)
    locations = installed_locations()

    copied = copy_database(sqlite_address(str(file)), server, locations)
    assert (copied["requests"], copied["tracks"], copied["user_settings"]) == (1, 2, 1)
    engine = create_engine(server)
    with Session(engine) as session:
        _check(session)
        # an empty JSON value is empty in the database too
        empty = select(UserSettings).where(UserSettings.recent_languages.is_(None))
        assert len(session.scalars(empty).all()) == 1
        # new rows are numbered after the copied ones
        track = Track(request_id="r1", title="Три", lyrics_status="pending")
        session.add(track)
        session.flush()
        assert track.id == 10
        session.rollback()
    engine.dispose()

    back = tmp_path / "back.db"
    copy_database(server, sqlite_address(str(back)), locations)
    engine = create_engine(sqlite_address(str(back)))
    with Session(engine) as session:
        _check(session)
    engine.dispose()
    with sqlite3.connect(file) as old, sqlite3.connect(back) as new:
        for table in ("requests", "tracks", "user_settings", "alembic_version"):
            rows = f"SELECT * FROM {table} ORDER BY 1"
            assert old.execute(rows).fetchall() == new.execute(rows).fetchall()


async def test_a_copy_that_fails_leaves_no_rows(server: URL, tmp_path) -> None:
    file = tmp_path / "ownify.db"
    await _migrated_file(file)
    with sqlite3.connect(file) as connection:
        connection.execute("PRAGMA foreign_keys=OFF")
        connection.execute("UPDATE tracks SET request_id = 'gone' WHERE id = 9")
    with pytest.raises(Exception, match="foreign key"):
        copy_database(sqlite_address(str(file)), server, installed_locations())
    engine = create_engine(server)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM requests")) == 0
    engine.dispose()


async def test_only_an_empty_database_is_written(server: URL, tmp_path) -> None:
    file = tmp_path / "ownify.db"
    await _migrated_file(file)
    source = sqlite_address(str(file))
    copy_database(source, server, installed_locations())
    with pytest.raises(CopyError, match="not empty"):
        copy_database(source, server, installed_locations())


def test_an_empty_source_is_refused(server: URL, tmp_path) -> None:
    file = tmp_path / "other.db"
    sqlite3.connect(file).close()
    with pytest.raises(CopyError, match="not a database of Ownify"):
        copy_database(sqlite_address(str(file)), server, [])
    engine = create_engine(server)
    assert inspect(engine).get_table_names() == []
    engine.dispose()


async def test_the_command_copies_between_the_file_and_the_address(
    server: URL, tmp_path, monkeypatch, capsys
) -> None:
    file = tmp_path / "ownify.db"
    await _migrated_file(file)
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    try:
        assert main([str(file)]) == 1
        assert "DATABASE_URL is empty" in capsys.readouterr().err

        monkeypatch.setenv("DATABASE_URL", server.render_as_string(hide_password=False))
        get_settings.cache_clear()
        assert main([str(tmp_path / "none.db")]) == 1
        assert main([str(file)]) == 0
        assert "tracks: 2" in capsys.readouterr().out
        assert main(["--to-file", str(file)]) == 1
        assert main(["--to-file", str(tmp_path / "back.db")]) == 0
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


async def test_the_backup_holds_the_server_database_as_a_file(
    server: URL, tmp_path
) -> None:
    data = tmp_path / "data"
    file = data / "backend" / "ownify.db"
    file.parent.mkdir(parents=True)
    await _migrated_file(file)
    copy_database(sqlite_address(str(file)), server, installed_locations())
    # the file of before the move stays in place, and is not the database
    file.write_bytes(b"old")

    engine = _async_engine(server)
    service = BackupService(
        Settings(DATA_DIR=str(data), BACKUP_DIR=str(tmp_path / "backups")),
        engine,
        locations=installed_locations(),
    )
    archive = await service.create_backup_now()
    await engine.dispose()

    assert archive is not None
    with tarfile.open(archive) as tar:
        assert tar.getnames().count("backend/ownify.db") == 1
        tar.extract("backend/ownify.db", tmp_path / "out", filter="data")
    copy = create_engine(sqlite_address(str(tmp_path / "out/backend/ownify.db")))
    with Session(copy) as session:
        _check(session)
    copy.dispose()
