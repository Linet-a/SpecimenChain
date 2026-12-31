from fastapi.testclient import TestClient

from app.main import create_app


client = TestClient(create_app())


def test_health_endpoint_returns_success():
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200


def test_health_endpoint_returns_expected_structure():
    response = client.get("/api/v1/health/live")

    payload = response.json()

    assert payload["status"] == "healthy"
    assert payload["service"] == "SpecimenChain API"
    assert payload["version"] == "0.1.0"


def test_openapi_schema_is_available():
    response = client.get("/api/v1/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert schema["info"]["title"] == "SpecimenChain API"
    assert "/api/v1/health/live" in schema["paths"]