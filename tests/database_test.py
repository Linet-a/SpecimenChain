import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.db.base import Base
from app.db.models.specimen import SpecimenModel
from app.db.session import build_engine, build_session_factory
from app.main import create_app


@pytest.fixture
def test_db_url(tmp_path: Path) -> str:
    env_url = os.getenv("SPECIMEN_CHAIN_TEST_DATABASE_URL")
    if env_url:
        return env_url
    return f"sqlite:///{tmp_path / 'test_database.db'}"


def _prepare_db(database_url: str) -> None:
    engine = build_engine(database_url)
    try:
        Base.metadata.create_all(bind=engine)
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM specimens"))
    finally:
        engine.dispose()


def test_specimen_persists_across_app_restarts(test_db_url: str):
    _prepare_db(test_db_url)

    first_app = create_app(database_url=test_db_url)
    with TestClient(first_app) as first_client:
        create_response = first_client.post(
            "/api/v1/specimens",
            json={"type": "blood", "collection_facility": "COL-01"},
        )
        assert create_response.status_code == 201
        created = create_response.json()

    second_app = create_app(database_url=test_db_url)
    with TestClient(second_app) as second_client:
        get_response = second_client.get(f"/api/v1/specimens/{created['id']}")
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
    test_db_url: str, specimen_type: str, state: str, version: int
):
    _prepare_db(test_db_url)
    engine = build_engine(test_db_url)
    session_factory = build_session_factory(engine)
    now = datetime.now(timezone.utc)

    try:
        with session_factory() as session:
            session.add(
                SpecimenModel(
                    id=uuid4(),
                    type=specimen_type,
                    collection_facility="COL-01",
                    current_facility="COL-01",
                    state=state,
                    version=version,
                    created_at=now,
                    updated_at=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
    finally:
        engine.dispose()


def test_failed_transaction_rolls_back_all_changes(test_db_url: str):
    _prepare_db(test_db_url)
    engine = build_engine(test_db_url)
    session_factory = build_session_factory(engine)
    now = datetime.now(timezone.utc)

    try:
        with session_factory() as session:
            session.add(
                SpecimenModel(
                    id=uuid4(),
                    type="blood",
                    collection_facility="COL-01",
                    current_facility="COL-01",
                    state="REGISTERED",
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
            )
            session.add(
                SpecimenModel(
                    id=uuid4(),
                    type="blood",
                    collection_facility="COL-01",
                    current_facility="COL-01",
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
    finally:
        engine.dispose()
