from dataclasses import dataclass
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.facility import FacilityModel
from app.db.models.organisation import OrganisationModel
from app.db.models.user import (
    RoleModel,
    UserModel,
    UserPermissionModel,
    UserRoleModel,
)


@dataclass(frozen=True)
class AuthenticatedUser:
    """In-request security principal loaded fresh from the database."""

    id: UUID
    email: str
    organisation_id: UUID
    organisation_code: str
    roles: frozenset[str]
    facility_permissions: frozenset[tuple[UUID, str, str]]

    def has_any_role(self, *required_roles: str) -> bool:
        return bool(self.roles.intersection(required_roles))

    def has_facility_permission(self, facility_id: UUID, permission: str) -> bool:
        return any(
            perm_facility_id == facility_id and perm_name == permission
            for perm_facility_id, _, perm_name in self.facility_permissions
        )


@dataclass(frozen=True)
class UserAuthRecord:
    """User record with password hash for credential verification."""

    user: UserModel
    organisation_code: str


class AuthRepository:
    """Database access for authentication, roles, permissions, and facilities."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_user_by_email(self, email: str) -> Optional[UserAuthRecord]:
        stmt = (
            select(UserModel, OrganisationModel.code)
            .join(
                OrganisationModel,
                OrganisationModel.id == UserModel.organisation_id,
            )
            .where(UserModel.email == email.lower())
        )
        row = self._session.execute(stmt).first()
        if row is None:
            return None
        return UserAuthRecord(user=row[0], organisation_code=row[1])

    def get_authenticated_user(self, user_id: UUID) -> Optional[AuthenticatedUser]:
        stmt = (
            select(UserModel, OrganisationModel.code, OrganisationModel.is_active)
            .join(
                OrganisationModel,
                OrganisationModel.id == UserModel.organisation_id,
            )
            .where(UserModel.id == user_id)
        )
        row = self._session.execute(stmt).first()
        if row is None:
            return None

        user_model, org_code, org_is_active = row
        if not user_model.is_active or not org_is_active:
            return None

        role_rows = self._session.scalars(
            select(RoleModel.name)
            .join(UserRoleModel, UserRoleModel.role_id == RoleModel.id)
            .where(UserRoleModel.user_id == user_id)
        ).all()

        perm_rows = self._session.execute(
            select(
                UserPermissionModel.facility_id,
                FacilityModel.code,
                UserPermissionModel.permission,
            )
            .join(
                FacilityModel,
                FacilityModel.id == UserPermissionModel.facility_id,
            )
            .where(
                UserPermissionModel.user_id == user_id,
                FacilityModel.organisation_id == user_model.organisation_id,
                FacilityModel.is_active.is_(True),
            )
        ).all()

        return AuthenticatedUser(
            id=user_model.id,
            email=user_model.email,
            organisation_id=user_model.organisation_id,
            organisation_code=org_code,
            roles=frozenset(role_rows),
            facility_permissions=frozenset(
                (facility_id, facility_code, permission)
                for facility_id, facility_code, permission in perm_rows
            ),
        )

    def get_facility_by_code(
        self, organisation_id: UUID, code: str
    ) -> Optional[FacilityModel]:
        stmt = select(FacilityModel).where(
            FacilityModel.organisation_id == organisation_id,
            FacilityModel.code == code,
            FacilityModel.is_active.is_(True),
        )
        return self._session.scalar(stmt)
