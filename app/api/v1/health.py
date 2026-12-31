from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings


router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


@router.get(
    "/live",
    response_model=HealthResponse,
    summary="Check application liveness",
)
async def health_check() -> HealthResponse:
    """
    Verify that the application process is running.

    This endpoint does not verify database or external
    service availability. Those checks belong in a
    separate readiness endpoint when dependencies exist.
    """

    settings = get_settings()

    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
    )