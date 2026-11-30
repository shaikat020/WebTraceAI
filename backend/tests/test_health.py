from fastapi.testclient import TestClient
from app.main import app


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/api/health")
        head_response = client.head("/api/health")
    assert response.status_code == 200
    assert head_response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "WebTrace AI"
    assert "gemini_configured" in data
    assert "gemini_model" in data
