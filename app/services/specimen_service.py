from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.repositories.specimen_repository import SQLAlchemySpecimenRepository
from app.schemas.enums import SpecimenState
from app.schemas.specimen import SpecimenCreate, SpecimenResponse


class SpecimenNotFoundError(Exception):
    """Raised when a requested specimen does not exist."""

    def __init__(self, specimen_id: UUID) -> None:
        self.specimen_id = specimen_id
        super().__init__(f"Specimen '{specimen_id}' not found.")


class SpecimenService:
    """
    Application service encapsulating Stage 1 specimen business rules.
    """

    def __init__(self, repository: SQLAlchemySpecimenRepository) -> None:
        self._repository = repository

    def register_specimen(self, payload: SpecimenCreate) -> SpecimenResponse:
        """
        Register a new specimen with server-assigned metadata.

        Assigns a UUID identifier, sets ``current_facility`` to the
        collection facility, initializes ``state`` to ``REGISTERED``,
        sets ``version`` to ``1``, and records a UTC timestamp.
        """
        specimen = SpecimenResponse(
            id=uuid4(),
            type=payload.type,
            collection_facility=payload.collection_facility,
            current_facility=payload.collection_facility,
            state=SpecimenState.REGISTERED,
            version=1,
            created_at=datetime.now(timezone.utc),
        )
        return self._repository.save(specimen)

    def get_specimen(self, specimen_id: UUID) -> SpecimenResponse:
        """
        Retrieve a registered specimen by identifier.

        Raises ``SpecimenNotFoundError`` if no specimen exists with
        the given identifier.
        """
        specimen = self._repository.get_by_id(specimen_id)
        if specimen is None:
            raise SpecimenNotFoundError(specimen_id)
        return specimen
