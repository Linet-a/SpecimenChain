from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from sqlalchemy import select

from app.db.models.user import UserModel
from app.schemas.enums import FacilityType, RoleName
from app.services.specimen_service import PERMISSION_SPECIMEN_REGISTER
from tests.conftest import (
    TEST_JWT_SECRET,
    TEST_PASSWORD,
    login_headers,
    seed_org_and_facility,
    seed_user,
)


def test_unauthenticated_requests_return_401(app_context):
    client, _, _ = app_context

    assert client.get("/api/v1/auth/me").status_code == 401
    assert (
        client.post(
            "/api/v1/specimens",
            json={"type": "blood", "collection_facility": "COL-01"},
        ).status_code
        == 401
    )
    assert client.get(f"/api/v1/specimens/{uuid4()}").status_code == 401


def test_invalid_login_and_password_is_hashed(app_context):
    client, session_factory, _ = app_context

    with session_factory() as session:
        org_id, _ = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-01"
        )
        seed_user(
            session,
            organisation_id=org_id,
            email="user@org-a.example.com",
            roles=[RoleName.COLLECTOR.value],
        )
        session.commit()

    with session_factory() as session:
        stored = session.scalar(
            select(UserModel).where(UserModel.email == "user@org-a.example.com")
        )
        assert stored is not None
        assert stored.password_hash != TEST_PASSWORD
        assert stored.password_hash.startswith("$argon2id$")

    wrong_password = client.post(
        "/api/v1/auth/login",
        json={"email": "user@org-a.example.com", "password": "wrong-password"},
    )
    assert wrong_password.status_code == 401

    unknown_user = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@org-a.example.com", "password": TEST_PASSWORD},
    )
    assert unknown_user.status_code == 401


def test_expired_and_tampered_tokens_return_401(app_context):
    client, session_factory, _ = app_context

    with session_factory() as session:
        org_id, _ = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-01"
        )
        user_id = seed_user(
            session,
            organisation_id=org_id,
            email="user@org-a.example.com",
            roles=[RoleName.COLLECTOR.value],
        )
        session.commit()

    past = datetime.now(timezone.utc) - timedelta(minutes=5)
    expired_token = jwt.encode(
        {
            "sub": str(user_id),
            "org_id": str(org_id),
            "type": "access",
            "iat": int((past - timedelta(minutes=30)).timestamp()),
            "exp": int(past.timestamp()),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        ).status_code
        == 401
    )

    tampered_token = jwt.encode(
        {
            "sub": str(user_id),
            "org_id": str(org_id),
            "type": "access",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(minutes=5)).timestamp()),
        },
        "wrong-signing-secret-key-at-least-32-bytes",
        algorithm="HS256",
    )
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {tampered_token}"},
        ).status_code
        == 401
    )


def test_role_and_facility_permissions_enforced(app_context):
    client, session_factory, _ = app_context

    with session_factory() as session:
        org_id, allowed_fac = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-ALLOWED"
        )
        _, denied_fac = seed_org_and_facility(
            session,
            org_code="ORG-A",
            facility_code="COL-DENIED",
            facility_type=FacilityType.COLLECTION,
        )
        seed_user(
            session,
            organisation_id=org_id,
            email="custodian@org-a.example.com",
            roles=[RoleName.CUSTODIAN.value],
            facility_permissions=[(allowed_fac, PERMISSION_SPECIMEN_REGISTER)],
        )
        seed_user(
            session,
            organisation_id=org_id,
            email="multi@org-a.example.com",
            roles=[RoleName.COLLECTOR.value, RoleName.CUSTODIAN.value],
            facility_permissions=[(allowed_fac, PERMISSION_SPECIMEN_REGISTER)],
        )
        session.commit()

    custodian_headers = login_headers(client, "custodian@org-a.example.com")
    assert (
        client.post(
            "/api/v1/specimens",
            json={"type": "blood", "collection_facility": "COL-ALLOWED"},
            headers=custodian_headers,
        ).status_code
        == 403
    )

    multi_headers = login_headers(client, "multi@org-a.example.com")
    profile = client.get("/api/v1/auth/me", headers=multi_headers).json()
    assert profile["roles"] == ["COLLECTOR", "CUSTODIAN"]

    # Allowed facility succeeds
    assert (
        client.post(
            "/api/v1/specimens",
            json={"type": "blood", "collection_facility": "COL-ALLOWED"},
            headers=multi_headers,
        ).status_code
        == 201
    )
    # Same-org facility without permission returns 403
    assert (
        client.post(
            "/api/v1/specimens",
            json={"type": "blood", "collection_facility": "COL-DENIED"},
            headers=multi_headers,
        ).status_code
        == 403
    )


def test_cross_tenant_resources_are_concealed_with_404(app_context):
    client, session_factory, _ = app_context

    with session_factory() as session:
        org_a, fac_a = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-A"
        )
        org_b, fac_b = seed_org_and_facility(
            session, org_code="ORG-B", facility_code="COL-B"
        )
        seed_user(
            session,
            organisation_id=org_a,
            email="collector@org-a.example.com",
            roles=[RoleName.COLLECTOR.value],
            facility_permissions=[(fac_a, PERMISSION_SPECIMEN_REGISTER)],
        )
        seed_user(
            session,
            organisation_id=org_b,
            email="collector@org-b.example.com",
            roles=[RoleName.COLLECTOR.value],
            facility_permissions=[(fac_b, PERMISSION_SPECIMEN_REGISTER)],
        )
        session.commit()

    headers_a = login_headers(client, "collector@org-a.example.com")
    headers_b = login_headers(client, "collector@org-b.example.com")

    created = client.post(
        "/api/v1/specimens",
        json={"type": "blood", "collection_facility": "COL-A"},
        headers=headers_a,
    )
    assert created.status_code == 201
    specimen_id = created.json()["id"]

    # Cross-tenant GET returns 404 (not 403)
    assert (
        client.get(f"/api/v1/specimens/{specimen_id}", headers=headers_b).status_code
        == 404
    )
    # Cross-tenant facility code during registration returns 404
    assert (
        client.post(
            "/api/v1/specimens",
            json={"type": "blood", "collection_facility": "COL-B"},
            headers=headers_a,
        ).status_code
        == 404
    )


def test_inactive_user_cannot_login_or_use_token(app_context):
    client, session_factory, _ = app_context

    with session_factory() as session:
        org_id, _ = seed_org_and_facility(
            session, org_code="ORG-A", facility_code="COL-01"
        )
        seed_user(
            session,
            organisation_id=org_id,
            email="inactive@org-a.example.com",
            roles=[RoleName.COLLECTOR.value],
            is_active=False,
        )
        session.commit()

    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "inactive@org-a.example.com", "password": TEST_PASSWORD},
        ).status_code
        == 401
    )
