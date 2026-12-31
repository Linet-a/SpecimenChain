"""
Explicit development seed script for Stage 3 local testing.

Never executed automatically on app startup. Supply the dev user password
via the ``SEED_PASSWORD`` environment variable (or enter it when prompted).
"""

import getpass
import os
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models.facility import FacilityModel
from app.db.models.organisation import OrganisationModel
from app.db.models.user import (
    RoleModel,
    UserModel,
    UserPermissionModel,
    UserRoleModel,
)
from app.db.session import build_engine, build_session_factory
from app.schemas.enums import FacilityType, RoleName
from app.services.specimen_service import PERMISSION_SPECIMEN_REGISTER


def main() -> None:
    password = os.getenv("SEED_PASSWORD") or getpass.getpass(
        "Enter password for dev seed user (collector@org-a.example.com): "
    )
    if not password:
        raise SystemExit("Password cannot be empty.")

    settings = get_settings()
    engine = build_engine(settings.database_url)
    session_factory = build_session_factory(engine)
    now = datetime.now(timezone.utc)

    try:
        with session_factory() as session:
            org = session.scalar(
                select(OrganisationModel).where(OrganisationModel.code == "ORG-A")
            )
            if org is None:
                org = OrganisationModel(
                    id=uuid4(),
                    name="Organisation A (Dev)",
                    code="ORG-A",
                    is_active=True,
                    created_at=now,
                )
                session.add(org)
                session.flush()

            facility = session.scalar(
                select(FacilityModel).where(
                    FacilityModel.organisation_id == org.id,
                    FacilityModel.code == "COL-03",
                )
            )
            if facility is None:
                facility = FacilityModel(
                    id=uuid4(),
                    organisation_id=org.id,
                    code="COL-03",
                    name="Collection Centre 03",
                    facility_type=FacilityType.COLLECTION.value,
                    is_active=True,
                    created_at=now,
                )
                session.add(facility)
                session.flush()

            collector_role = session.scalar(
                select(RoleModel).where(RoleModel.name == RoleName.COLLECTOR.value)
            )
            if collector_role is None:
                collector_role = RoleModel(
                    id=uuid4(), name=RoleName.COLLECTOR.value
                )
                session.add(collector_role)
                session.flush()

            email = "collector@org-a.example.com"
            user = session.scalar(
                select(UserModel).where(UserModel.email == email)
            )
            if user is None:
                user = UserModel(
                    id=uuid4(),
                    organisation_id=org.id,
                    email=email,
                    password_hash=hash_password(password),
                    is_active=True,
                    created_at=now,
                )
                session.add(user)
                session.flush()
                session.add(
                    UserRoleModel(
                        user_id=user.id,
                        role_id=collector_role.id,
                        assigned_at=now,
                    )
                )
                session.add(
                    UserPermissionModel(
                        id=uuid4(),
                        user_id=user.id,
                        facility_id=facility.id,
                        permission=PERMISSION_SPECIMEN_REGISTER,
                        granted_at=now,
                    )
                )

            session.commit()
            print(f"Seeded ORG-A, facility COL-03, and user {email}.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
