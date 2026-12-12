"""Health endpoint used by Docker, monitoring and humans."""

from fastapi import APIRouter
from pydantic import BaseModel

from due_soon import __version__

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    version: str


@router.get("/health", summary="Check that the service is running")
def health() -> HealthResponse:
    return HealthResponse(status="ok", version=__version__)
