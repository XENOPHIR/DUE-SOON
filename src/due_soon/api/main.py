"""FastAPI application factory."""

import logging
import time

from fastapi import FastAPI, Request

from due_soon import __version__
from due_soon.api.routes import health
from due_soon.core.config import get_settings
from due_soon.core.logging import configure_logging

logger = logging.getLogger("due_soon.api")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="DUE-SOON API",
        version=__version__,
        description="Personal tracker of study and career deadlines.",
        openapi_url="/v1/openapi.json",
        docs_url="/docs",
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    app.include_router(health.router, prefix="/v1")
    return app


app = create_app()
