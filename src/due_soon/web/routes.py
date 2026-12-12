"""Pages of the web app. They are thin shells: the data comes from the JSON API with the session
cookie, so every rule (sign-in, access, validation) lives in one place."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from due_soon import __version__
from due_soon.core.timezones import known_timezones

WEB_DIR = Path(__file__).parent
STATIC_DIR = WEB_DIR / "static"

templates = Jinja2Templates(directory=WEB_DIR / "templates")
templates.env.globals["version"] = __version__

TYPES = {
    "exam": "Exam",
    "independent_work": "Independent work",
    "interview": "Interview",
    "documents": "Documents",
    "other": "Other",
}
PRIORITIES = {"high": "High", "medium": "Medium", "low": "Low"}

router = APIRouter(include_in_schema=False)


def _page(request: Request, name: str, **context: object) -> HTMLResponse:
    return templates.TemplateResponse(request, name, context)


@router.get("/")
def home() -> RedirectResponse:
    return RedirectResponse("/now", status_code=303)


@router.get("/login")
def login_page(request: Request) -> HTMLResponse:
    return _page(request, "login.html")


@router.get("/now")
def now_page(request: Request) -> HTMLResponse:
    return _page(request, "now.html", active="now")


@router.get("/deadlines")
def deadlines_page(request: Request) -> HTMLResponse:
    return _page(request, "deadlines.html", active="deadlines", types=TYPES, priorities=PRIORITIES)


@router.get("/deadlines/new")
def new_deadline_page(request: Request) -> HTMLResponse:
    return _page(
        request, "deadline.html", active="new", deadline_id=None, types=TYPES, priorities=PRIORITIES
    )


@router.get("/deadlines/{deadline_id}")
def deadline_page(request: Request, deadline_id: int) -> HTMLResponse:
    return _page(
        request,
        "deadline.html",
        active="deadlines",
        deadline_id=deadline_id,
        types=TYPES,
        priorities=PRIORITIES,
    )


@router.get("/settings")
def settings_page(request: Request) -> HTMLResponse:
    return _page(request, "settings.html", active="settings", timezones=sorted(known_timezones()))
