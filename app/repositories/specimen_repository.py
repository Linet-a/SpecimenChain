from typing import Dict, Optional
from uuid import UUID

from app.schemas.specimen import SpecimenResponse


class InMemorySpecimenRepository:
    """
    Temporary in-memory repository for Stage 1 specimen storage.

    Stores deep copies so callers cannot mutate persisted records
    outside repository operations.
    """

    def __init__(self) -> None:
        self._specimens: Dict[UUID, SpecimenResponse] = {}

    def save(self, specimen: SpecimenResponse) -> SpecimenResponse:
        """Persist a specimen record and return a stored copy."""
        stored = specimen.model_copy(deep=True)
        self._specimens[stored.id] = stored
        return stored.model_copy(deep=True)

    def get_by_id(self, specimen_id: UUID) -> Optional[SpecimenResponse]:
        """Return a copy of the specimen matching ``specimen_id``, or ``None``."""
        specimen = self._specimens.get(specimen_id)
        if specimen is None:
            return None
        return specimen.model_copy(deep=True)
