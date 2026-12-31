import os
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.base import Base
from app.main import create_app


@pytest.fixture
def test_db_url(tmp_path: Path) -> str:
    env_url = os.getenv("SPECIMEN_CHAIN_TEST_DATABASE_URL")
    if env_url:
        return env_url
    return f"sqlite:///{tmp_path / 'test_specimens.db'}"


@pytest.fixture
def client(test_db_url: str):
    app = create_app(database_url=test_db_url)
    Base.metadata.create_all(bind=app.state.db_engine)
    with app.state.db_engine.begin() as conn:
        conn.execute(text("DELETE FROM specimens"))
    with TestClient(app) as test_client:
        yield test_client


def test_register_specimen_returns_created_with_server_fields(client: TestClient):
    response = client.post(
        "/api/v1/specimens",
        json={"type": "blood", "collection_facility": "  COL-03  "},
    )

    assert response.status_code == 201
    payload = response.json()

    UUID(payload["id"])  # valid server-generated UUID
    assert payload["type"] == "blood"
    assert payload["collection_facility"] == "COL-03"
    assert payload["current_facility"] == "COL-03"
    assert payload["state"] == "REGISTERED"
    assert payload["version"] == 1

    created_at = datetime.fromisoformat(payload["created_at"].replace("Z", "+00:00"))
    assert created_at.tzinfo is not None


def test_register_specimen_generates_distinct_ids(client: TestClient):
    first = client.post(
        "/api/v1/specimens",
        json={"type": "blood", "collection_facility": "COL-01"},
    )
    second = client.post(
        "/api/v1/specimens",
        json={"type": "urine", "collection_facility": "COL-02"},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] != second.json()["id"]


def test_get_specimen_returns_registered_specimen(client: TestClient):
    created = client.post(
        "/api/v1/specimens",
        json={"type": "saliva", "collection_facility": "COL-07"},
    ).json()

    response = client.get(f"/api/v1/specimens/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_specimen_returns_404(client: TestClient):
    response = client.get(f"/api/v1/specimens/{uuid4()}")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_specimen_with_invalid_uuid_returns_422(client: TestClient):
    response = client.get("/api/v1/specimens/not-a-uuid")

    assert response.status_code == 422


def test_register_specimen_rejects_invalid_type(client: TestClient):
    response = client.post(
        "/api/v1/specimens",
        json={"type": "unknown_type", "collection_facility": "COL-03"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"collection_facility": "COL-03"},
        {"type": "blood"},
        {"type": "blood", "collection_facility": "   "},
        {"type": "blood", "collection_facility": "X" * 51},
    ],
)
def test_register_specimen_rejects_invalid_payloads(client: TestClient, body: dict):
    response = client.post("/api/v1/specimens", json=body)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "protected_field,value",
    [
        ("id", str(uuid4())),
        ("current_facility", "LAB-99"),
        ("state", "COMPLETED"),
        ("version", 5),
        ("created_at", "2026-01-01T00:00:00Z"),
        ("unexpected_field", "nope"),
    ],
)
def test_register_specimen_rejects_protected_and_extra_fields(
    client: TestClient, protected_field: str, value: object
):
    payload = {
        "type": "blood",
        "collection_facility": "COL-03",
        protected_field: value,
    }
    response = client.post("/api/v1/specimens", json=payload)

    assert response.status_code == 422


def test_openapi_schema_includes_specimen_endpoints(client: TestClient):
    response = client.get("/api/v1/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/specimens" in paths
    assert "post" in paths["/api/v1/specimens"]
    assert "/api/v1/specimens/{specimen_id}" in paths
    assert "get" in paths["/api/v1/specimens/{specimen_id}"]
