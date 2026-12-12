import json
from pathlib import Path

from due_soon.api.main import create_app

OPENAPI_FILE = Path(__file__).resolve().parents[1] / "docs" / "openapi.json"


def test_published_openapi_file_matches_the_app():
    published = json.loads(OPENAPI_FILE.read_text(encoding="utf-8"))

    assert published == create_app().openapi(), (
        "docs/openapi.json is out of date: run python -m due_soon.cli export-openapi"
    )


def test_every_error_response_uses_the_common_error_format():
    spec = create_app().openapi()

    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            for status, response in operation["responses"].items():
                if status.startswith(("4", "5")) and status != "503":
                    schema = response["content"]["application/json"]["schema"]
                    assert schema == {"$ref": "#/components/schemas/ErrorResponse"}, (
                        method,
                        path,
                        status,
                    )
