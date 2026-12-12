import logging

from due_soon.api.main import create_app


def startup_warnings(caplog):
    return [r.message for r in caplog.records if r.name == "due_soon.startup"]


def test_a_temporary_secret_key_is_reported_at_startup(caplog, settings_env):
    settings_env()

    with caplog.at_level(logging.WARNING, logger="due_soon.startup"):
        create_app()

    assert any("SECRET_KEY is not set" in message for message in startup_warnings(caplog))


def test_no_warning_when_a_secret_key_is_configured(caplog, settings_env):
    settings_env(secret_key="x" * 40)

    with caplog.at_level(logging.WARNING, logger="due_soon.startup"):
        create_app()

    assert startup_warnings(caplog) == []
