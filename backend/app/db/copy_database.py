"""Copy the whole database between an SQLite file and PostgreSQL.

    python -m app.db.copy_database /data/backend/ownify.db
        the file into the database of DATABASE_URL
    python -m app.db.copy_database --to-file /data/backend/copy.db
        the database of DATABASE_URL into a new file

The target must be empty. Its tables are made by the migrations, at the
revisions of the source, so the copy is the database the source was: the next
start of the backend brings either to the newest revisions. Everything is
written in one transaction — a copy that fails leaves no rows behind. The
daily backup uses the same function for a PostgreSQL database.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Iterable
from pathlib import Path

from alembic import command
from sqlalchemy import (
    JSON,
    Connection,
    MetaData,
    Table,
    create_engine,
    func,
    insert,
    inspect,
    select,
    text,
)
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

from app.config import get_settings
from app.db.address import postgres_address, sqlite_address
from app.db.migrations import alembic_config
from app.db.serialization import store_json
from app.extensions import ExtensionRegistry
from app.extensions.runtime import dormant_migrations

logger = logging.getLogger(__name__)

_HISTORY = "alembic_version"
_ROWS_AT_ONCE = 500


class CopyError(Exception):
    """The databases cannot be copied as asked; the message says why."""


def installed_locations() -> list[Path]:
    """The version locations of every installed extension, enabled or not."""
    return dormant_migrations(ExtensionRegistry())


def _tables(connection: Connection) -> MetaData:
    """The tables as they are in the database, without the history."""
    metadata = MetaData()
    metadata.reflect(connection, only=lambda name, _: name != _HISTORY)
    for table in metadata.tables.values():
        for column in table.columns:
            if isinstance(column.type, JSON):
                # an empty value stays empty, not the JSON word ``null``
                column.type = JSON(none_as_null=True)
    return metadata


def _copy_table(source: Connection, target: Connection, old: Table, new: Table) -> int:
    names = [column.name for column in new.columns if column.name in old.columns]
    rows = source.execution_options(yield_per=_ROWS_AT_ONCE).execute(
        select(*(old.columns[name] for name in names))
    )
    copied = 0
    for part in rows.mappings().partitions(_ROWS_AT_ONCE):
        target.execute(insert(new), [dict(row) for row in part])
        copied += len(part)
    return copied


def _continue_numbering(target: Connection, tables: Iterable[Table]) -> None:
    """Let PostgreSQL number new rows after the copied ones."""
    for table in tables:
        for column in table.primary_key.columns:
            sequence = target.scalar(
                select(func.pg_get_serial_sequence(f'"{table.name}"', column.name))
            )
            if sequence is None:
                continue
            last = target.scalar(select(func.max(column)))
            if last is not None:
                target.execute(select(func.setval(sequence, last)))


def copy_database(
    source: URL, target: URL, locations: Iterable[Path | str]
) -> dict[str, int]:
    """Copy every row of ``source`` into the empty ``target``; rows per table.

    ``locations`` are the version locations of the extensions whose tables
    the source may hold. Blocking: call it from a thread.
    """
    source_engine = create_engine(source, poolclass=NullPool)
    target_engine = create_engine(
        target, poolclass=NullPool, json_serializer=store_json
    )
    try:
        with target_engine.connect() as connection:
            if inspect(connection).get_table_names():
                raise CopyError("the target database is not empty")
        reading = source_engine.connect()
        if source_engine.dialect.name == "postgresql":
            # one moment of the database, however long the copy takes
            reading = reading.execution_options(isolation_level="REPEATABLE READ")
        with reading, reading.begin():
            if not inspect(reading).has_table(_HISTORY):
                raise CopyError("the source is not a database of Ownify")
            revisions = reading.scalars(
                text(f"SELECT version_num FROM {_HISTORY}")
            ).all()
            config = alembic_config(target, locations)
            for revision in revisions:
                command.upgrade(config, revision)
            old = _tables(reading)
            with target_engine.begin() as writing:
                new = _tables(writing)
                copied = {
                    table.name: _copy_table(
                        reading, writing, old.tables[table.name], table
                    )
                    for table in new.sorted_tables
                    if table.name in old.tables
                }
                if target_engine.dialect.name == "postgresql":
                    _continue_numbering(writing, new.sorted_tables)
        return copied
    finally:
        source_engine.dispose()
        target_engine.dispose()


def _addresses(file: str, to_file: bool) -> tuple[URL, URL]:
    database_url = get_settings().database_url
    if not database_url.strip():
        raise CopyError("DATABASE_URL is empty: set the address of PostgreSQL first")
    server = postgres_address(database_url)
    if to_file:
        if Path(file).exists():
            raise CopyError(f"{file} already exists")
        return server, sqlite_address(file)
    if not Path(file).is_file():
        raise CopyError(f"{file} does not exist")
    return sqlite_address(file), server


def main(arguments: list[str] | None = None) -> int:
    """The command line; ``0`` when everything is copied."""
    parser = argparse.ArgumentParser(
        prog="python -m app.db.copy_database",
        description="Copy the database between an SQLite file and DATABASE_URL.",
    )
    parser.add_argument("file", help="the SQLite file")
    parser.add_argument(
        "--to-file",
        action="store_true",
        help="write the database of DATABASE_URL into a new file",
    )
    options = parser.parse_args(arguments)
    try:
        source, target = _addresses(options.file, options.to_file)
        copied = copy_database(source, target, installed_locations())
    except (CopyError, RuntimeError, SQLAlchemyError) as error:
        print(f"not copied: {error}", file=sys.stderr)
        return 1
    for name, rows in sorted(copied.items()):
        print(f"{name}: {rows}")
    print(f"copied: {sum(copied.values())} rows of {len(copied)} tables")
    return 0


if __name__ == "__main__":
    sys.exit(main())
