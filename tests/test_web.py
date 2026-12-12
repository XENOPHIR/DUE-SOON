import pytest
from fastapi.testclient import TestClient

from due_soon.api.main import create_app


@pytest.fixture
def web():
    return TestClient(create_app())


@pytest.mark.parametrize(
    ("path", "heading", "script"),
    [
        ("/login", "Sign in", "login.js"),
        ("/now", "What to do now", "now.js"),
        ("/deadlines", "All deadlines", "deadlines.js"),
        ("/deadlines/new", "New deadline", "deadline.js"),
        ("/deadlines/7", "Deadline", "deadline.js"),
        ("/settings", "Settings", "settings.js"),
    ],
)
def test_every_page_renders_with_its_script(web, path, heading, script):
    response = web.get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert f"<h1>{heading}</h1>" in response.text
    assert '<script src="/static/app.js" defer></script>' in response.text
    assert f'<script src="/static/{script}" defer></script>' in response.text


def test_the_home_page_opens_the_agenda(web):
    response = web.get("/", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/now"


@pytest.mark.parametrize(
    "name",
    ["app.js", "login.js", "now.js", "deadlines.js", "deadline.js", "settings.js", "style.css"],
)
def test_static_files_are_served(web, name):
    assert web.get(f"/static/{name}").status_code == 200


def test_the_edit_page_tells_the_script_which_deadline_to_load(web):
    assert 'data-deadline-id="7"' in web.get("/deadlines/7").text
    assert 'data-deadline-id=""' in web.get("/deadlines/new").text


def test_the_settings_page_suggests_time_zones(web):
    assert '<option value="Asia/Baku">' in web.get("/settings").text


def test_pages_and_the_api_send_security_headers(web):
    for path in ("/now", "/v1/health"):
        headers = web.get(path).headers
        assert "default-src 'self'" in headers["content-security-policy"]
        assert "frame-ancestors 'none'" in headers["content-security-policy"]
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["x-frame-options"] == "DENY"
        assert headers["referrer-policy"] == "same-origin"


def test_the_api_docs_page_keeps_working(web):
    response = web.get("/docs")

    assert response.status_code == 200
    assert "content-security-policy" not in response.headers
