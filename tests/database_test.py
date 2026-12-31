from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models.specimen import SpecimenModel
from app.main import create_app
from tests.conftest import (
    TEST_JWT_SECRET,
    login_headers,
    seed_org_and_facility,
)


def test_specimen_persists_across_app_restarts(app_context, seeded_collector):
    _, _, test_db_url = app_context
    first_client, headers = seeded_collector

    create_response = first_client.post(
        "/api/v1/specimens",
        json={"type": "blood", "collection_facility": "COL-03"},
        headers=headers,
    )
    assert create_response.status_code == 201
    created = create_response.json()

    second_app = create_app(database_url=test_db_url, jwt_secret_key=TEST_JWT_SECRET)
    with TestClient(second_app) as second_client:
        second_headers = login_headers(second_client, "collector@org-a.example.com")
        get_response = second_client.get(
            f"/api/v1/specimens/{created['id']}",
            headers=second_headers,
        )
        assert get_response.status_code == 200
        assert get_response.json() == created


@pytest.mark.parametrize(
    "specimen_type,state,version",
    [
        ("invalid_type", "REGISTERED", 1),
        ("blood", "UNKNOWN_STATE", 1),
        ("blood", "REGISTERED", 0),
    ],
)
def test_database_check_constraints_reject_invalid_rows(
    app_context, specimen_type: str, state: str, version: int
):
    _, session_factory, _ = app_context
    now = datetime.now(timezone.utc)

    with session_factory() as session:
        org_id, facility_id = seed_org_and_facility(
            session, org_code="ORG-DB", facility_code="COL-99"
        )
        session.commit()

        session.add(
            SpecimenModel(
                id=uuid4(),
                organisation_id=org_id,
                type=specimen_type,
                collection_facility_id=facility_id,
                current_facility_id=facility_id,
                state=state,
                version=version,
                created_at=now,
                updated_at=now,
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_failed_transaction_rolls_back_all_changes(app_context):
    _, session_factory, _ = app_context
    now = datetime.now(timezone.utc)

    with session_factory() as session:
        org_id, facility_id = seed_org_and_facility(
            session, org_code="ORG-TX", facility_code="COL-88"
        )
        session.commit()

        session.add(
            SpecimenModel(
                id=uuid4(),
                organisation_id=org_id,
                type="blood",
                collection_facility_id=facility_id,
                current_facility_id=facility_id,
                state="REGISTERED",
                version=1,
                created_at=now,
                updated_at=now,
            )
        )
        session.add(
            SpecimenModel(
                id=uuid4(),
                organisation_id=org_id,
                type="blood",
                collection_facility_id=facility_id,
                current_facility_id=facility_id,
                state="REGISTERED",
                version=0,  # violates ck_specimens_version_positive
                created_at=now,
                updated_at=now,
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

    with session_factory() as verification_session:
        rows = verification_session.scalars(select(SpecimenModel)).all()
        assert rows == []
