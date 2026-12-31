"""The address of the database: a file, or a server from ``DATABASE_URL``."""

import pytest

from app.config import Settings
from app.db.address import engine_address, postgres_address
from app.db.migrations import alembic_config


def test_without_an_address_the_file_stays_the_database() -> None:
    url = engine_address(Settings(DATABASE_URL=" ", DATABASE_PATH="/data/x.db"))
    assert str(url) == "sqlite+aiosqlite:////data/x.db"


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_every_spelling_uses_the_same_driver(scheme: str) -> None:
    settings = Settings(DATABASE_URL=f"{scheme}://me:p%40ss@db:5433/music")
    url = engine_address(settings)
    assert url.drivername == "postgresql+psycopg"
    assert (url.host, url.port, url.database) == ("db", 5433, "music")
    assert url.password == "p@ss"


@pytest.mark.parametrize(
    "value",
    ["mysql://me:hidden@db/music", "postgresql://me:hidden@db", "hidden", "a:hidden@"],
)
def test_another_address_is_refused_without_repeating_it(value: str) -> None:
    with pytest.raises(RuntimeError, match="DATABASE_URL is not an address") as caught:
        postgres_address(value)
    assert "hidden" not in str(caught.value)


def test_an_encoded_password_survives_the_migration_config() -> None:
    url = postgres_address("postgresql://me:p%40%25ss@db/music")
    config = alembic_config(url)
    assert config.get_main_option("sqlalchemy.url") == url.render_as_string(
        hide_password=False
    )
