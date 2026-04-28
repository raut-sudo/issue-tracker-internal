"""
Alembic migration environment.

Supports both offline (SQL script) and online (live DB) migration modes
using SQLAlchemy's async engine. Database URL is sourced exclusively from
app settings to keep .env the single source of truth.
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy import Connection, pool
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context

# ── Alembic bootstrap ─────────────────────────────────────────────────────────
# Must happen before app imports so logging is configured first.
alembic_config = context.config

if alembic_config.config_file_name is not None:
    fileConfig(alembic_config.config_file_name)

# ── App imports ───────────────────────────────────────────────────────────────
# Placed after sys.path is set via `prepend_sys_path` in alembic.ini.
# Importing app.models registers all ORM classes with Base.metadata.
import app.models  # noqa: F401, E402
from app.core.config import settings  # noqa: E402
from app.core.database import Base  # noqa: E402

# Override the URL defined in alembic.ini with the value from app settings,
# so .env remains the single source of truth for the database connection.
alembic_config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

target_metadata = Base.metadata


# ── Offline mode ──────────────────────────────────────────────────────────────


def run_migrations_offline() -> None:
    """Run migrations without a live DB connection.

    Emits SQL to stdout so it can be reviewed or piped to a file.
    Useful for generating migration scripts in CI or air-gapped environments.
    """
    url = alembic_config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


# ── Online mode ───────────────────────────────────────────────────────────────


def _apply_migrations(connection: Connection) -> None:
    """Configure the Alembic context for a live connection and run migrations.

    Intended to be called via ``connection.run_sync`` from an async context.
    """
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations against a live database using an async engine.

    Uses NullPool so each migration run gets a fresh connection and no
    connection is held open between Alembic commands.
    """
    engine = create_async_engine(
        alembic_config.get_main_option("sqlalchemy.url"),
        poolclass=pool.NullPool,
    )

    async with engine.connect() as connection:
        await connection.run_sync(_apply_migrations)

    await engine.dispose()


# ── Entry point ───────────────────────────────────────────────────────────────

if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
