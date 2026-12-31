"""Run the suite against PostgreSQL: ``pytest -p tests.postgres_databases``.

The tests open SQLite files and in-memory databases of their own. With this
plugin and ``TEST_DATABASE_URL`` each of those is a schema of its own on that
server instead: the same file name is the same schema, every ``:memory:`` a
new one. Tests that are about SQLite itself carry ``pytest.mark.sqlite`` and
are left out.
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import pytest
import sqlalchemy.ext.asyncio as sqlalchemy_asyncio
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

from app.db.address import postgres_address

_SERVER = postgres_address(os.environ["TEST_DATABASE_URL"])
_connect = sqlalchemy_asyncio.create_async_engine
_schemas: dict[str, str] = {}


def _schema_of(database: str | None) -> str:
    if database in (None, "", ":memory:"):
        return _new_schema()
    if database not in _schemas:
        _schemas[database] = _new_schema()
    return _schemas[database]


def _new_schema() -> str:
    name = f"test_{uuid.uuid4().hex}"
    admin = create_engine(_SERVER)
    with admin.begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {name}"))
    admin.dispose()
    return name


def _create_async_engine(url: Any, **options: Any) -> Any:
    url = make_url(url)
    if not url.drivername.startswith("sqlite"):
        return _connect(url, **options)
    # a test does not always dispose of its engine, and a server has few places
    options["poolclass"] = NullPool
    schema = _schema_of(url.database)
    options["connect_args"] = {"options": f"-csearch_path={schema}"}
    return _connect(_SERVER, **options)


# before any test module imports the name
sqlalchemy_asyncio.create_async_engine = _create_async_engine


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    skip = pytest.mark.skip(reason="about SQLite itself")
    for item in items:
        if item.get_closest_marker("sqlite"):
            item.add_marker(skip)
