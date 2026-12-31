from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.schemas.specimen import SpecimenCreate, SpecimenResponse
from app.services.specimen_service import (
    SpecimenNotFoundError,
    SpecimenService,
)


router = APIRouter(
    prefix="/specimens",
    tags=["Specimens"],
)


def get_specimen_service(request: Request) -> SpecimenService:
    """Provide a SpecimenService backed by the application repository."""
    return SpecimenService(request.app.state.specimen_repository)


@router.post(
    "",
    response_model=SpecimenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new specimen",
)
async def register_specimen(
    payload: SpecimenCreate,
    service: SpecimenService = Depends(get_specimen_service),
) -> SpecimenResponse:
    """Register a specimen and return it with server-assigned fields."""
    return service.register_specimen(payload)


@router.get(
    "/{specimen_id}",
    response_model=SpecimenResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve a specimen",
)
async def get_specimen(
    specimen_id: UUID,
    service: SpecimenService = Depends(get_specimen_service),
) -> SpecimenResponse:
    """Retrieve a registered specimen by its server-generated UUID."""
    try:
        return service.get_specimen(specimen_id)
    except SpecimenNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
