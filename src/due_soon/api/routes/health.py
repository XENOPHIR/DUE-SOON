"""Health endpoint used by Docker, monitoring and humans."""

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from due_soon import __version__
from due_soon.db.session import get_db

logger = logging.getLogger("due_soon.health")

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    version: str
    database: Literal["ok", "unavailable"]


@router.get(
    "/health",
    summary="Check that the service and its database are available",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": HealthResponse,
            "description": "The database does not answer",
        }
    },
)
def health(response: Response, db: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.warning("database check failed", extra={"error": str(exc.__cause__ or exc)})
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="unavailable", version=__version__, database="unavailable")
    return HealthResponse(status="ok", version=__version__, database="ok")
