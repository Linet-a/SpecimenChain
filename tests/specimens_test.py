from datetime import datetime
from uuid import UUID, uuid4

import pytest


def test_register_specimen_returns_created_with_server_fields(seeded_collector):
    client, headers = seeded_collector
    response = client.post(
        "/api/v1/specimens",
        json={"type": "blood", "collection_facility": "  COL-03  "},
        headers=headers,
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


def test_register_specimen_generates_distinct_ids(seeded_collector):
    client, headers = seeded_collector
    first = client.post(
        "/api/v1/specimens",
        json={"type": "blood", "collection_facility": "COL-01"},
        headers=headers,
    )
    second = client.post(
        "/api/v1/specimens",
        json={"type": "urine", "collection_facility": "COL-02"},
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] != second.json()["id"]


def test_get_specimen_returns_registered_specimen(seeded_collector):
    client, headers = seeded_collector
    created = client.post(
        "/api/v1/specimens",
        json={"type": "saliva", "collection_facility": "COL-07"},
        headers=headers,
    ).json()

    response = client.get(f"/api/v1/specimens/{created['id']}", headers=headers)

    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_specimen_returns_404(seeded_collector):
    client, headers = seeded_collector
    response = client.get(f"/api/v1/specimens/{uuid4()}", headers=headers)

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_specimen_with_invalid_uuid_returns_422(seeded_collector):
    client, headers = seeded_collector
    response = client.get("/api/v1/specimens/not-a-uuid", headers=headers)

    assert response.status_code == 422


def test_register_specimen_rejects_invalid_type(seeded_collector):
    client, headers = seeded_collector
    response = client.post(
        "/api/v1/specimens",
        json={"type": "unknown_type", "collection_facility": "COL-03"},
        headers=headers,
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
def test_register_specimen_rejects_invalid_payloads(seeded_collector, body: dict):
    client, headers = seeded_collector
    response = client.post("/api/v1/specimens", json=body, headers=headers)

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
    seeded_collector, protected_field: str, value: object
):
    client, headers = seeded_collector
    payload = {
        "type": "blood",
        "collection_facility": "COL-03",
        protected_field: value,
    }
    response = client.post("/api/v1/specimens", json=payload, headers=headers)

    assert response.status_code == 422


def test_openapi_schema_includes_specimen_and_auth_endpoints(seeded_collector):
    client, _ = seeded_collector
    response = client.get("/api/v1/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/me" in paths
    assert "/api/v1/specimens" in paths
    assert "post" in paths["/api/v1/specimens"]
    assert "/api/v1/specimens/{specimen_id}" in paths
    assert "get" in paths["/api/v1/specimens/{specimen_id}"]
