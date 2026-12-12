import pytest
from sqlalchemy import text

from due_soon.core.config import Settings, get_settings
from due_soon.db.session import get_db, get_engine, get_session_factory


def clear_cached_settings_and_engine():
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()


@pytest.fixture
def settings_from_environment(monkeypatch, database_url):
    monkeypatch.setenv("DATABASE_URL", database_url)
    clear_cached_settings_and_engine()
    yield
    get_engine().dispose()
    clear_cached_settings_and_engine()


def test_get_db_opens_a_session_on_the_configured_database(settings_from_environment):
    sessions = get_db()
    session = next(sessions)

    assert session.execute(text("SELECT 1")).scalar_one() == 1

    sessions.close()


def test_database_password_is_hidden_in_settings_output():
    settings = Settings(database_url="postgresql+psycopg://due_soon:secret-password@db/due_soon")

    assert "secret-password" not in repr(settings)
    assert "secret-password" not in str(settings.model_dump())
