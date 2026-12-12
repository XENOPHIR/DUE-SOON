"""Shared test fixtures.

Database tests need TEST_DATABASE_URL pointing at an empty PostgreSQL database, for example
postgresql+psycopg://due_soon:due_soon@localhost:5432/due_soon_test.
Without it they are skipped; CI always sets it.
"""

import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, create_engine, make_url
from sqlalchemy.orm import Session

from due_soon.api.main import create_app
from due_soon.core import security
from due_soon.core.config import Settings, get_settings
from due_soon.db.session import get_db

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"

# Tests never read the developer's .env file: settings come from defaults and the test itself
Settings.model_config["env_file"] = None
get_settings.cache_clear()


def alembic_config(connection: Connection) -> Config:
    """Alembic config that migrates over the given connection and leaves logging alone."""
    config = Config(ALEMBIC_INI)
    config.attributes["connection"] = connection
    config.attributes["configure_logging"] = False
    return config


@pytest.fixture(scope="session")
def make_alembic_config() -> Callable[[Connection], Config]:
    return alembic_config


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    # The tests drop and recreate every table, so never point them at real data
    if not (make_url(url).database or "").endswith("_test"):
        pytest.exit("TEST_DATABASE_URL must name a database ending in _test", returncode=2)
    return url


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    """Engine for the test database, migrated down and up once per test run."""
    engine = create_engine(database_url)
    with engine.begin() as connection:
        config = alembic_config(connection)
        command.downgrade(config, "base")
        command.upgrade(config, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """Session whose changes are rolled back after each test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        session = Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        yield session
        session.close()
        transaction.rollback()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """API client whose requests run in the test session (over HTTPS, so secure cookies work)."""
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """Cheap argon2 settings keep the tests fast; the app itself uses the library defaults."""
    cheap = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)
    monkeypatch.setattr(security, "password_hasher", cheap)


@pytest.fixture
def settings_env(monkeypatch) -> Iterator[Callable[..., None]]:
    """Change settings for one test, for example settings_env(registration_mode="closed")."""

    def apply(**values: str) -> None:
        for name, value in values.items():
            monkeypatch.setenv(name.upper(), value)
        get_settings.cache_clear()

    yield apply
    get_settings.cache_clear()
