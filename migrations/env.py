"""Alembic environment: runs migrations with the same database settings as the API."""

from alembic import context
from sqlalchemy import Connection, create_engine, pool

from due_soon.core.config import get_settings
from due_soon.core.logging import configure_logging
from due_soon.db.models import Base

config = context.config
target_metadata = Base.metadata

# Tests switch this off to keep pytest's log capture untouched
if config.attributes.get("configure_logging", True):
    configure_logging(get_settings().log_level)


def run_migrations_offline() -> None:
    """Print the SQL instead of running it: alembic upgrade head --sql."""
    context.configure(
        url=get_settings().database_url.get_secret_value(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_on(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # Tests pass an open connection; everywhere else the URL comes from DATABASE_URL
    connection = config.attributes.get("connection")
    if connection is not None:
        run_on(connection)
        return

    engine = create_engine(get_settings().database_url.get_secret_value(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        run_on(connection)
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
