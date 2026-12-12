import logging

from fastapi.testclient import TestClient

from due_soon import __version__
from due_soon.api.main import create_app


def test_health_returns_ok_and_version():
    client = TestClient(create_app())

    response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_every_request_is_logged_with_duration(caplog):
    client = TestClient(create_app())

    with caplog.at_level(logging.INFO, logger="due_soon.api"):
        client.get("/v1/health")

    record = next(r for r in caplog.records if r.name == "due_soon.api")
    assert record.method == "GET"
    assert record.path == "/v1/health"
    assert record.status == 200
    assert record.duration_ms >= 0


def test_openapi_is_published_under_v1():
    client = TestClient(create_app())

    response = client.get("/v1/openapi.json")

    assert response.status_code == 200
    assert "/v1/health" in response.json()["paths"]


def test_configuring_logging_twice_keeps_one_json_handler():
    from due_soon.core.logging import HANDLER_NAME, configure_logging

    configure_logging()
    configure_logging()

    ours = [h for h in logging.getLogger().handlers if h.get_name() == HANDLER_NAME]
    assert len(ours) == 1
