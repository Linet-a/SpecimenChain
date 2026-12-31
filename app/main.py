from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.db.session import build_engine, build_session_factory


def create_app(database_url: Optional[str] = None) -> FastAPI:
    """
    Construct and configure the SpecimenChain application.
    """

    settings = get_settings()
    engine = build_engine(
        database_url or settings.database_url,
        echo=settings.database_echo,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        app.state.db_engine.dispose()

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
        lifespan=lifespan,
    )

    application.state.settings = settings
    application.state.db_engine = engine
    application.state.session_factory = build_session_factory(engine)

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
