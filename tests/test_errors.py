import logging

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

from due_soon.api.errors import AppError
from due_soon.api.main import create_app


def app_with_test_routes():
    app = create_app()

    @app.get("/v1/test/count")
    def count(limit: int):
        return {"limit": limit}

    @app.get("/v1/test/conflict")
    def conflict():
        raise AppError(409, "already_exists", "It already exists", headers={"X-Test": "yes"})

    @app.get("/v1/test/crash")
    def crash():
        raise RuntimeError("database password is secret-password")

    @app.get("/v1/test/unusual-status")
    def unusual_status():
        raise HTTPException(status_code=499, detail="Client closed the request")

    class Note(BaseModel):
        text: str

    @app.post("/v1/test/notes")
    def add_note(note: Note):
        return note

    return app


def test_unknown_path_returns_404_in_the_error_format():
    response = TestClient(create_app()).get("/v1/nothing-here")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Not Found", "details": []}
    }


def test_wrong_method_returns_405_in_the_error_format():
    response = TestClient(create_app()).delete("/v1/health")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


def test_validation_errors_list_each_field():
    response = TestClient(app_with_test_routes()).get("/v1/test/count?limit=many")

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert [detail["field"] for detail in error["details"]] == ["query.limit"]
    assert "many" not in response.text


def test_app_errors_keep_their_status_code_and_headers():
    response = TestClient(app_with_test_routes()).get("/v1/test/conflict")

    assert response.status_code == 409
    assert response.headers["X-Test"] == "yes"
    assert response.json() == {
        "error": {"code": "already_exists", "message": "It already exists", "details": []}
    }


def test_unexpected_errors_return_500_without_internal_details(caplog):
    client = TestClient(app_with_test_routes(), raise_server_exceptions=False)

    with caplog.at_level(logging.INFO):
        response = client.get("/v1/test/crash")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret-password" not in response.text
    request_log = next(r for r in caplog.records if r.name == "due_soon.api")
    assert request_log.status == 500
    assert any(r.name == "due_soon.errors" for r in caplog.records)


def test_a_missing_request_body_is_reported_as_the_body_field():
    response = TestClient(app_with_test_routes()).post("/v1/test/notes")

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "body"


def test_unusual_status_codes_get_a_generic_error_code():
    response = TestClient(app_with_test_routes()).get("/v1/test/unusual-status")

    assert response.status_code == 499
    assert response.json()["error"] == {
        "code": "error",
        "message": "Client closed the request",
        "details": [],
    }
