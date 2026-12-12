"""FastAPI application factory."""

import logging
import time

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from due_soon import __version__
from due_soon.api.errors import ErrorResponse, install_error_handlers
from due_soon.api.routes import agenda, auth, deadlines, health, me
from due_soon.core.config import get_settings
from due_soon.core.logging import configure_logging
from due_soon.core.rate_limit import RateLimiter
from due_soon.web import routes as web

logger = logging.getLogger("due_soon.api")
startup_logger = logging.getLogger("due_soon.startup")

# Pages may load scripts, styles and data only from this site, and cannot be framed
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
    "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    if settings.secret_key_is_temporary:
        startup_logger.warning(
            "SECRET_KEY is not set: using a temporary key, sign-ins end when the app restarts"
        )

    app = FastAPI(
        title="DUE-SOON API",
        version=__version__,
        description="Personal tracker of study and career deadlines.",
        openapi_url="/v1/openapi.json",
        docs_url="/docs",
        responses={500: {"model": ErrorResponse, "description": "Unexpected server error"}},
    )
    install_error_handlers(app)
    # Brute-force protection for one app process: per client address
    app.state.login_limiter = RateLimiter(limit=5, window_seconds=60)
    app.state.register_limiter = RateLimiter(limit=5, window_seconds=3600)

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        started = time.perf_counter()
        status = 500  # stays 500 if the request fails with an unexpected error
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            logger.info(
                "request",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status": status,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                },
            )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        # The API docs page loads Swagger UI from a CDN, so it keeps the browser defaults
        if not request.url.path.startswith("/docs"):
            response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        return response

    app.include_router(health.router, prefix="/v1")
    app.include_router(auth.router, prefix="/v1")
    app.include_router(me.router, prefix="/v1")
    app.include_router(deadlines.router, prefix="/v1")
    app.include_router(agenda.router, prefix="/v1")
    app.include_router(web.router)
    app.mount("/static", StaticFiles(directory=web.STATIC_DIR), name="static")
    return app


app = create_app()
