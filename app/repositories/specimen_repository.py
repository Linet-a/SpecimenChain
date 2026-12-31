from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models.specimen import SpecimenModel
from app.schemas.enums import SpecimenState, SpecimenType
from app.schemas.specimen import SpecimenResponse


def _ensure_utc(value: datetime) -> datetime:
    """Ensure timestamps retain UTC timezone info across DB dialects."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _to_response(model: SpecimenModel) -> SpecimenResponse:
    return SpecimenResponse(
        id=model.id,
        type=SpecimenType(model.type),
        collection_facility=model.collection_facility,
        current_facility=model.current_facility,
        state=SpecimenState(model.state),
        version=model.version,
        created_at=_ensure_utc(model.created_at),
    )


class SQLAlchemySpecimenRepository:
    """Database-backed repository for specimen persistence."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, specimen: SpecimenResponse) -> SpecimenResponse:
        """Insert a specimen row and flush within the active transaction."""
        model = SpecimenModel(
            id=specimen.id,
            type=specimen.type.value,
            collection_facility=specimen.collection_facility,
            current_facility=specimen.current_facility,
            state=specimen.state.value,
            version=specimen.version,
            created_at=specimen.created_at,
            updated_at=specimen.created_at,
        )
        self._session.add(model)
        self._session.flush()
        return _to_response(model)

    def get_by_id(self, specimen_id: UUID) -> Optional[SpecimenResponse]:
        """Return the specimen matching ``specimen_id``, or ``None``."""
        model = self._session.get(SpecimenModel, specimen_id)
        if model is None:
            return None
        return _to_response(model)
