"""Alembic tests: the core branch's schema parity + the startup dispatch paths."""

import json
import os
import sqlite3
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.migrations import (
    CORE_BASELINE,
    LEGACY_HEAD,
    alembic_config,
    ensure_database_directory,
    run_startup_migrations,
)
from app.db.models import Base

pytestmark = pytest.mark.sqlite

_HEAD = "core_0020"
CORE_TABLES = (
    "artist_biographies",
    "artist_names",
    "artist_releases",
    "artists",
    "device_codes",
    "devices",
    "extension_jobs",
    "glossary_terms",
    "held_notifications",
    "inbox_files",
    "invitations",
    "llm_cache",
    "llm_calls",
    "llm_usage",
    "lyrics_cache",
    "processed_events",
    "requests",
    "server_state",
    "server_users",
    "similar_tracks",
    "tracks",
    "user_settings",
    "weekly_albums",
)


def dump_schema(db_path: Path, tables: tuple[str, ...] | None = None) -> dict:
    """Columns, indexes and foreign keys of every table (or of ``tables``)."""
    conn = sqlite3.connect(db_path)
    try:
        names = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%' AND name != 'alembic_version' "
                "ORDER BY name"
            )
        ]
        schema: dict[str, dict] = {}
        for table in names:
            if tables is not None and table not in tables:
                continue
            schema[table] = {
                "columns": sorted(
                    (row[1], row[2].upper(), row[3], row[4], row[5])
                    for row in conn.execute(f"PRAGMA table_info({table})")
                ),
                "indexes": sorted(
                    row[0]
                    for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'index' "
                        f"AND tbl_name = '{table}' AND name NOT LIKE 'sqlite_%'"
                    )
                ),
                "foreign_keys": sorted(
                    (row[2], row[3], row[4], row[6])
                    for row in conn.execute(f"PRAGMA foreign_key_list({table})")
                ),
            }
        return schema
    finally:
        conn.close()


def _versions(db_path: Path) -> set[str]:
    conn = sqlite3.connect(db_path)
    try:
        return {
            row[0] for row in conn.execute("SELECT version_num FROM alembic_version")
        }
    finally:
        conn.close()


def _table_names(db_path: Path) -> list[str]:
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    finally:
        conn.close()
    return [row[0] for row in rows]


def _engine(db_path: Path):
    return create_async_engine(f"sqlite+aiosqlite:///{db_path}")


def test_core_branch_matches_the_core_models(tmp_path) -> None:
    """The core branch builds exactly the core's tables of ``models.py``."""
    create_all_db = tmp_path / "create_all.db"
    migrated_db = tmp_path / "migrated.db"
    engine = create_engine(f"sqlite:///{create_all_db}")
    Base.metadata.create_all(
        engine, tables=[Base.metadata.tables[name] for name in CORE_TABLES]
    )
    engine.dispose()

    command.upgrade(alembic_config(str(migrated_db)), "heads")

    assert dump_schema(migrated_db) == dump_schema(create_all_db)
    assert _versions(migrated_db) == {_HEAD}


def test_core_branch_downgrades_to_nothing(tmp_path) -> None:
    db_path = tmp_path / "down.db"
    cfg = alembic_config(str(db_path))
    command.upgrade(cfg, "heads")

    command.downgrade(cfg, "base")

    assert _table_names(db_path) == ["alembic_version"]


@pytest.mark.asyncio
async def test_startup_fresh_db_creates_the_core_tables(tmp_path) -> None:
    db_path = tmp_path / "fresh.db"
    engine = _engine(db_path)

    action = await run_startup_migrations(engine, str(db_path))

    await engine.dispose()
    assert action == "fresh"
    assert _table_names(db_path) == ["alembic_version", *CORE_TABLES]
    assert _versions(db_path) == {_HEAD}


@pytest.mark.asyncio
async def test_startup_alembic_db_is_upgraded(tmp_path) -> None:
    db_path = tmp_path / "alembic.db"
    command.upgrade(alembic_config(str(db_path)), "heads")
    engine = _engine(db_path)

    action = await run_startup_migrations(engine, str(db_path))

    await engine.dispose()
    assert action == "upgraded"
    assert _versions(db_path) == {_HEAD}


@pytest.mark.asyncio
async def test_startup_moves_a_single_schema_db_to_the_core_branch(tmp_path) -> None:
    """A ``0014`` database no extension moved is stamped at the core baseline.

    Its tables already hold the baseline's schema (and more), so nothing of
    it is created; the rows stay, and the later core revisions apply.
    """
    db_path = tmp_path / "legacy.db"
    command.upgrade(alembic_config(str(db_path)), CORE_BASELINE)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("UPDATE alembic_version SET version_num = ?", (LEGACY_HEAD,))
        conn.execute(
            "INSERT INTO requests (id, telegram_user_id, source_type, status, "
            "created_at, updated_at) VALUES ('a', 7, 'text', 'completed', "
            "'2026-01-01', '2026-01-01')"
        )
        conn.commit()
    finally:
        conn.close()
    engine = _engine(db_path)

    action = await run_startup_migrations(engine, str(db_path))

    await engine.dispose()
    assert action == "moved"
    assert _versions(db_path) == {_HEAD}
    conn = sqlite3.connect(db_path)
    try:
        assert conn.execute("SELECT id FROM requests").fetchall() == [("a",)]
    finally:
        conn.close()


@pytest.mark.asyncio
async def test_startup_refuses_an_unknown_revision(tmp_path) -> None:
    """A revision of a module that is not installed is never stamped over."""
    db_path = tmp_path / "module.db"
    command.upgrade(alembic_config(str(db_path)), "heads")
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("INSERT INTO alembic_version VALUES ('karaoke_0001')")
        conn.commit()
    finally:
        conn.close()
    engine = _engine(db_path)

    with pytest.raises(RuntimeError, match="karaoke_0001"):
        await run_startup_migrations(engine, str(db_path))
    await engine.dispose()


@pytest.mark.asyncio
async def test_startup_refuses_tables_without_history(tmp_path) -> None:
    db_path = tmp_path / "history.db"
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(
        engine, tables=[Base.metadata.tables[name] for name in CORE_TABLES]
    )
    engine.dispose()
    async_engine = _engine(db_path)

    with pytest.raises(RuntimeError, match="without migration history"):
        await run_startup_migrations(async_engine, str(db_path))
    await async_engine.dispose()


# ─── Database directory (fresh install) ──────────────────────────────────────


@pytest.mark.asyncio
async def test_startup_creates_missing_database_directory(tmp_path) -> None:
    """A fresh install without ./data/backend gets the directory created."""
    db_path = tmp_path / "data" / "backend" / "ownify.db"
    assert not db_path.parent.exists()
    engine = _engine(db_path)

    action = await run_startup_migrations(engine, str(db_path))

    await engine.dispose()
    assert action == "fresh"
    assert db_path.is_file()


def test_ensure_database_directory_skips_in_memory_and_uri_paths(tmp_path) -> None:
    ensure_database_directory(":memory:")
    ensure_database_directory("")
    ensure_database_directory("file:ownify?mode=memory&cache=shared")

    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(
    not hasattr(os, "geteuid") or os.geteuid() == 0,
    reason="permission checks need a non-root POSIX user",
)
def test_ensure_database_directory_explains_unwritable_parent(tmp_path) -> None:
    """A root-owned ./data (simulated read-only) yields an actionable error."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    data_dir.chmod(0o555)
    try:
        with pytest.raises(RuntimeError) as created:
            ensure_database_directory(str(data_dir / "backend" / "ownify.db"))
        with pytest.raises(RuntimeError) as unwritable:
            ensure_database_directory(str(data_dir / "ownify.db"))
    finally:
        data_dir.chmod(0o755)

    assert "cannot be created" in str(created.value)
    assert "chown" in str(created.value)
    assert f"{os.getuid()}:{os.getgid()}" in str(created.value)
    assert "is not writable" in str(unwritable.value)


def test_extension_settings_take_the_old_setting_columns(tmp_path) -> None:
    """``core_0002`` moves the two baseline setting columns into the JSON."""
    db_path = tmp_path / "settings.db"
    cfg = alembic_config(str(db_path))
    command.upgrade(cfg, CORE_BASELINE)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO user_settings (telegram_user_id, playlist_group_ratio, "
            "updated_at) VALUES (7, 0.5, '2026-01-01')"
        )
        conn.execute(
            "INSERT INTO user_settings (telegram_user_id, theme, updated_at) "
            "VALUES (8, 'dark', '2026-01-01')"
        )
        conn.commit()
    finally:
        conn.close()

    command.upgrade(cfg, "heads")

    conn = sqlite3.connect(db_path)
    try:
        rows = dict(
            conn.execute(
                "SELECT telegram_user_id, extension_settings FROM user_settings"
            ).fetchall()
        )
    finally:
        conn.close()
    assert json.loads(rows[7]) == {"playlist_group_ratio": 0.5}
    assert rows[8] is None


def test_interface_language_keeps_the_settings(tmp_path) -> None:
    """``core_0003`` adds empty columns; the values of a user stay."""
    db_path = tmp_path / "language.db"
    cfg = alembic_config(str(db_path))
    command.upgrade(cfg, "core_0002")
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO user_settings (telegram_user_id, target_language, theme, "
        "extension_settings, updated_at) "
        "VALUES (7, 'de', 'telegram', '{\"volume\": 3}', '2026-01-01')"
    )
    conn.commit()
    conn.close()

    command.upgrade(cfg, "heads")

    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT target_language, theme, extension_settings, updated_at, "
        "interface_language, telegram_language, recent_languages FROM user_settings"
    ).fetchone()
    conn.close()
    assert row == ("de", "telegram", '{"volume": 3}', "2026-01-01", None, None, None)
