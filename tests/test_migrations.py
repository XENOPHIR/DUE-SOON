from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect

from due_soon.db.models import Base


def test_migrations_go_down_and_up_cleanly(engine, make_alembic_config):
    with engine.connect() as connection:
        transaction = connection.begin()
        config = make_alembic_config(connection)

        command.downgrade(config, "base")
        assert not inspect(connection).has_table("deadlines")

        command.upgrade(config, "head")
        assert inspect(connection).has_table("deadlines")

        transaction.rollback()


def test_models_match_the_migrations(engine):
    with engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)

    assert differences == []
