"""Which database the backend uses: an SQLite file or a PostgreSQL server."""

from __future__ import annotations

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

from app.config import Settings

_POSTGRES_DRIVER = "postgresql+psycopg"
_POSTGRES_NAMES = frozenset({"postgres", "postgresql", _POSTGRES_DRIVER})


def postgres_address(value: str) -> URL:
    """Read a ``DATABASE_URL``; the driver is always the one of this image.

    Raises:
        RuntimeError: When it is no address of a PostgreSQL database. The
            message never repeats the value: it holds a password.
    """
    try:
        url = make_url(value.strip())
    except (ArgumentError, ValueError):
        url = None
    if url is None or url.drivername not in _POSTGRES_NAMES or not url.database:
        raise RuntimeError(
            "DATABASE_URL is not an address of a PostgreSQL database — expected "
            "postgresql://user:password@host:5432/database; leave it empty to "
            "keep the SQLite file of DATABASE_PATH"
        )
    return url.set(drivername=_POSTGRES_DRIVER)


def sqlite_address(path: str) -> URL:
    """The address of an SQLite file for a synchronous engine."""
    return URL.create("sqlite", database=path)


def engine_address(settings: Settings) -> URL:
    """The address the application's own (asynchronous) engine connects to."""
    if settings.database_url.strip():
        return postgres_address(settings.database_url)
    return URL.create("sqlite+aiosqlite", database=settings.database_path)
