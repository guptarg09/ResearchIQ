"""Smoke tests for top-level FastAPI application routes."""


def test_root_endpoint(client):
    """GET / returns a running status payload."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "ResearchIQ API is running"}


def test_health_endpoint(client):
    """GET /health returns healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
