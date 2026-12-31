from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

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
        collection_facility=model.collection_facility_rel.code,
        current_facility=model.current_facility_rel.code,
        state=SpecimenState(model.state),
        version=model.version,
        created_at=_ensure_utc(model.created_at),
    )


class SQLAlchemySpecimenRepository:
    """Tenant-scoped database repository for specimen persistence."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def save(
        self,
        *,
        specimen_id: UUID,
        organisation_id: UUID,
        specimen_type: SpecimenType,
        collection_facility_id: UUID,
        current_facility_id: UUID,
        state: SpecimenState,
        version: int,
        created_at: datetime,
    ) -> SpecimenResponse:
        """Insert a tenant-scoped specimen row and flush in the active transaction."""
        model = SpecimenModel(
            id=specimen_id,
            organisation_id=organisation_id,
            type=specimen_type.value,
            collection_facility_id=collection_facility_id,
            current_facility_id=current_facility_id,
            state=state.value,
            version=version,
            created_at=created_at,
            updated_at=created_at,
        )
        self._session.add(model)
        self._session.flush()
        loaded = self._session.scalar(
            select(SpecimenModel)
            .options(
                joinedload(SpecimenModel.collection_facility_rel),
                joinedload(SpecimenModel.current_facility_rel),
            )
            .where(
                SpecimenModel.id == specimen_id,
                SpecimenModel.organisation_id == organisation_id,
            )
        )
        assert loaded is not None
        return _to_response(loaded)

    def get_by_id(
        self, specimen_id: UUID, organisation_id: UUID
    ) -> Optional[SpecimenResponse]:
        """Return the specimen matching ``specimen_id`` inside ``organisation_id``."""
        stmt = (
            select(SpecimenModel)
            .options(
                joinedload(SpecimenModel.collection_facility_rel),
                joinedload(SpecimenModel.current_facility_rel),
            )
            .where(
                SpecimenModel.id == specimen_id,
                SpecimenModel.organisation_id == organisation_id,
            )
        )
        model = self._session.scalar(stmt)
        if model is None:
            return None
        return _to_response(model)
