from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.repositories.specimen_repository import InMemorySpecimenRepository


def create_app() -> FastAPI:
    """
    Construct and configure the SpecimenChain application.
    """

    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "A specimen lifecycle management API "
            "for registration, tracking, transfers "
            "and processing."
        ),
        debug=settings.debug,
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    )

    application.state.settings = settings
    application.state.specimen_repository = InMemorySpecimenRepository()

    @application.get("/")
    async def root():
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "documentation": "/docs",
        }

    application.include_router(
        api_router,
        prefix=settings.api_v1_prefix,
    )

    return application


app = create_app()
