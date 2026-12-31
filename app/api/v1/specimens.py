from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db_session
from app.repositories.auth_repository import AuthRepository, AuthenticatedUser
from app.repositories.specimen_repository import SQLAlchemySpecimenRepository
from app.schemas.enums import RoleName
from app.schemas.specimen import SpecimenCreate, SpecimenResponse
from app.services.specimen_service import (
    FacilityNotFoundError,
    FacilityPermissionDeniedError,
    SpecimenNotFoundError,
    SpecimenService,
)


router = APIRouter(
    prefix="/specimens",
    tags=["Specimens"],
)


def get_specimen_service(
    session: Session = Depends(get_db_session),
) -> SpecimenService:
    """Provide a SpecimenService backed by a request-scoped DB session."""
    return SpecimenService(
        SQLAlchemySpecimenRepository(session),
        AuthRepository(session),
    )


@router.post(
    "",
    response_model=SpecimenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new specimen",
)
async def register_specimen(
    payload: SpecimenCreate,
    current_user: AuthenticatedUser = Depends(require_roles(RoleName.COLLECTOR.value)),
    service: SpecimenService = Depends(get_specimen_service),
) -> SpecimenResponse:
    """Register a specimen inside the caller's organisation and facility scope."""
    try:
        return service.register_specimen(payload, actor=current_user)
    except FacilityNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except FacilityPermissionDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.get(
    "/{specimen_id}",
    response_model=SpecimenResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve a specimen",
)
async def get_specimen(
    specimen_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: SpecimenService = Depends(get_specimen_service),
) -> SpecimenResponse:
    """Retrieve a specimen scoped to the authenticated user's organisation."""
    try:
        return service.get_specimen(specimen_id, actor=current_user)
    except SpecimenNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
