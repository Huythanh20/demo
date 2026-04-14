from fastapi.testclient import TestClient

from app.main import create_app


client = TestClient(create_app())


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_catalog_has_seeded_courses():
    response = client.get("/api/v1/catalog/courses")
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total"] >= 1
    assert len(body["items"]) >= 1
