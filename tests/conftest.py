import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import Base
from app.db.models.facility import FacilityModel
from app.db.models.organisation import OrganisationModel
from app.db.models.user import (
    RoleModel,
    UserModel,
    UserPermissionModel,
    UserRoleModel,
)
from app.db.session import build_engine, build_session_factory
from app.main import create_app
from app.schemas.enums import FacilityType, RoleName
from app.services.specimen_service import PERMISSION_SPECIMEN_REGISTER

TEST_JWT_SECRET = "test-only-jwt-secret-key-at-least-32-bytes"
TEST_PASSWORD = "correct-horse-battery-staple"


def reset_database(database_url: str) -> None:
    if database_url.rstrip("/").endswith("/specimenchain"):
        raise RuntimeError(
            "Refusing to reset the dev 'specimenchain' database in tests."
        )
    engine = build_engine(database_url)
    try:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
    finally:
        engine.dispose()


def get_or_create_role(session: Session, name: str) -> RoleModel:
    role = session.scalar(select(RoleModel).where(RoleModel.name == name))
    if role is None:
        role = RoleModel(id=uuid4(), name=name)
        session.add(role)
        session.flush()
    return role


def seed_org_and_facility(
    session: Session,
    *,
    org_code: str,
    facility_code: str,
    facility_type: FacilityType = FacilityType.COLLECTION,
) -> tuple[UUID, UUID]:
    now = datetime.now(timezone.utc)
    org = session.scalar(
        select(OrganisationModel).where(OrganisationModel.code == org_code)
    )
    if org is None:
        org = OrganisationModel(
            id=uuid4(),
            name=f"Org {org_code}",
            code=org_code,
            is_active=True,
            created_at=now,
        )
        session.add(org)
        session.flush()

    facility = FacilityModel(
        id=uuid4(),
        organisation_id=org.id,
        code=facility_code,
        name=f"Facility {facility_code}",
        facility_type=facility_type.value,
        is_active=True,
        created_at=now,
    )
    session.add(facility)
    session.flush()
    return org.id, facility.id


def seed_user(
    session: Session,
    *,
    organisation_id: UUID,
    email: str,
    roles: list[str],
    facility_permissions: list[tuple[UUID, str]] | None = None,
    password: str = TEST_PASSWORD,
    is_active: bool = True,
) -> UUID:
    now = datetime.now(timezone.utc)
    user = UserModel(
        id=uuid4(),
        organisation_id=organisation_id,
        email=email.lower(),
        password_hash=hash_password(password),
        is_active=is_active,
        created_at=now,
    )
    session.add(user)
    session.flush()

    for role_name in roles:
        role = get_or_create_role(session, role_name)
        session.add(
            UserRoleModel(user_id=user.id, role_id=role.id, assigned_at=now)
        )

    for facility_id, permission in facility_permissions or []:
        session.add(
            UserPermissionModel(
                id=uuid4(),
                user_id=user.id,
                facility_id=facility_id,
                permission=permission,
                granted_at=now,
            )
        )

    session.flush()
    return user.id


def login_headers(
    client: TestClient, email: str, password: str = TEST_PASSWORD
) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_db_url(tmp_path: Path) -> str:
    env_url = os.getenv("SPECIMEN_CHAIN_TEST_DATABASE_URL")
    if env_url:
        return env_url
    return f"sqlite:///{tmp_path / 'test_specimenchain.db'}"


@pytest.fixture
def app_context(test_db_url: str):
    reset_database(test_db_url)
    app = create_app(database_url=test_db_url, jwt_secret_key=TEST_JWT_SECRET)
    session_factory = build_session_factory(app.state.db_engine)
    with TestClient(app) as client:
        yield client, session_factory, test_db_url


@pytest.fixture
def seeded_collector(app_context):
    client, session_factory, _ = app_context
    with session_factory() as session:
        org_id, col_03 = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-03"
        )
        _, col_01 = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-01"
        )
        _, col_02 = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-02"
        )
        _, col_07 = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-07"
        )
        seed_user(
            session,
            organisation_id=org_id,
            email="collector@org-a.example.com",
            roles=[RoleName.COLLECTOR.value],
            facility_permissions=[
                (col_03, PERMISSION_SPECIMEN_REGISTER),
                (col_01, PERMISSION_SPECIMEN_REGISTER),
                (col_02, PERMISSION_SPECIMEN_REGISTER),
                (col_07, PERMISSION_SPECIMEN_REGISTER),
            ],
        )
        session.commit()
    return client, login_headers(client, "collector@org-a.example.com")
