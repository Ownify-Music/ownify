"""Alembic migration environment (synchronous by design).

The sync driver is deliberate: running Alembic's async template from the
application lifespan would nest ``asyncio.run`` inside the running loop,
and DDL does not need async. The address is the config's ``sqlalchemy.url``
when set, falling back to the application settings for CLI usage.
"""

import sys
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import Settings  # noqa: E402
from app.db.address import postgres_address, sqlite_address  # noqa: E402
from app.db.models import Base  # noqa: E402

config = context.config

if not config.get_main_option("sqlalchemy.url"):
    settings = Settings()
    url = (
        postgres_address(settings.database_url)
        if settings.database_url.strip()
        else sqlite_address(settings.database_path)
    )
    address = url.render_as_string(hide_password=False).replace("%", "%%")
    config.set_main_option("sqlalchemy.url", address)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Emit SQL to stdout without a live DBAPI connection."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live connection."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
