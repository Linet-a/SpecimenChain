from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.repositories.auth_repository import AuthRepository, AuthenticatedUser
from app.repositories.specimen_repository import SQLAlchemySpecimenRepository
from app.schemas.enums import SpecimenState
from app.schemas.specimen import SpecimenCreate, SpecimenResponse

PERMISSION_SPECIMEN_REGISTER = "specimen:register"


class SpecimenNotFoundError(Exception):
    """Raised when a specimen does not exist in the caller's organisation."""

    def __init__(self, specimen_id: UUID) -> None:
        self.specimen_id = specimen_id
        super().__init__(f"Specimen '{specimen_id}' not found.")


class FacilityNotFoundError(Exception):
    """Raised when a facility code does not exist in the caller's organisation."""

    def __init__(self, facility_code: str) -> None:
        self.facility_code = facility_code
        super().__init__(f"Facility '{facility_code}' not found.")


class FacilityPermissionDeniedError(Exception):
    """Raised when the caller lacks required permission for a facility."""

    def __init__(self, facility_code: str, permission: str) -> None:
        self.facility_code = facility_code
        self.permission = permission
        super().__init__(
            f"Permission '{permission}' denied for facility '{facility_code}'."
        )


class SpecimenService:
    """Application service encapsulating tenant-scoped specimen business rules."""

    def __init__(
        self,
        repository: SQLAlchemySpecimenRepository,
        auth_repository: AuthRepository,
    ) -> None:
        self._repository = repository
        self._auth_repository = auth_repository

    def register_specimen(
        self,
        payload: SpecimenCreate,
        actor: AuthenticatedUser,
    ) -> SpecimenResponse:
        """
        Register a new specimen inside ``actor``'s organisation.

        Verifies that the collection facility exists in the actor's tenant
        (raising ``FacilityNotFoundError`` to conceal cross-tenant facilities)
        and that the actor holds ``specimen:register`` on that facility.
        """
        facility = self._auth_repository.get_facility_by_code(
            actor.organisation_id, payload.collection_facility
        )
        if facility is None:
            raise FacilityNotFoundError(payload.collection_facility)

        if not actor.has_facility_permission(
            facility.id, PERMISSION_SPECIMEN_REGISTER
        ):
            raise FacilityPermissionDeniedError(
                facility.code, PERMISSION_SPECIMEN_REGISTER
            )

        return self._repository.save(
            specimen_id=uuid4(),
            organisation_id=actor.organisation_id,
            specimen_type=payload.type,
            collection_facility_id=facility.id,
            current_facility_id=facility.id,
            state=SpecimenState.REGISTERED,
            version=1,
            created_at=datetime.now(timezone.utc),
        )

    def get_specimen(
        self,
        specimen_id: UUID,
        actor: AuthenticatedUser,
    ) -> SpecimenResponse:
        """
        Retrieve a specimen scoped to ``actor``'s organisation.

        Raises ``SpecimenNotFoundError`` if absent or owned by another tenant.
        """
        specimen = self._repository.get_by_id(specimen_id, actor.organisation_id)
        if specimen is None:
            raise SpecimenNotFoundError(specimen_id)
        return specimen
