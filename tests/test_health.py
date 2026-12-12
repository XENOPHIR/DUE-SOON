import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from due_soon import __version__
from due_soon.api.main import create_app
from due_soon.db.session import get_db


@pytest.fixture
def client_without_database():
    """API client whose database cannot be reached: nothing listens on port 1."""
    engine = create_engine(
        "postgresql+psycopg://due_soon@127.0.0.1:1/due_soon", connect_args={"connect_timeout": 2}
    )

    def unreachable_database():
        with Session(engine) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = unreachable_database
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


def test_health_is_ok_when_the_database_answers(client):
    response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__, "database": "ok"}


def test_health_returns_503_when_the_database_is_unavailable(client_without_database, caplog):
    with caplog.at_level(logging.WARNING, logger="due_soon.health"):
        response = client_without_database.get("/v1/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "version": __version__,
        "database": "unavailable",
    }
    assert any(record.message == "database check failed" for record in caplog.records)


def test_every_request_is_logged_with_duration(caplog):
    client = TestClient(create_app())

    with caplog.at_level(logging.INFO, logger="due_soon.api"):
        client.get("/v1/openapi.json")

    record = next(r for r in caplog.records if r.name == "due_soon.api")
    assert record.method == "GET"
    assert record.path == "/v1/openapi.json"
    assert record.status == 200
    assert record.duration_ms >= 0


def test_openapi_is_published_under_v1_and_documents_the_503():
    client = TestClient(create_app())

    response = client.get("/v1/openapi.json")

    assert response.status_code == 200
    health = response.json()["paths"]["/v1/health"]["get"]
    assert {"200", "503"} <= set(health["responses"])


def test_configuring_logging_twice_keeps_one_json_handler():
    from due_soon.core.logging import HANDLER_NAME, configure_logging

    configure_logging()
    configure_logging()

    ours = [h for h in logging.getLogger().handlers if h.get_name() == HANDLER_NAME]
    assert len(ours) == 1
