from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.base import APIBaseModel
from app.schemas.enums import SpecimenState, SpecimenType


class SpecimenCreate(APIBaseModel):
    """
    Data required from a client to register a specimen.
    """

    type: SpecimenType = Field(
        ...,
        description="Specimen classification.",
        examples=[SpecimenType.BLOOD],
    )

    collection_facility: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Identifier of the collection facility.",
        examples=["COL-03"],
    )


class SpecimenResponse(APIBaseModel):
    """
    Data returned to a client when a specimen is registered or retrieved.
    """

    id: UUID
    type: SpecimenType
    collection_facility: str
    current_facility: str
    state: SpecimenState
    version: int = Field(..., ge=1)
    created_at: datetime
