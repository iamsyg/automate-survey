import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient


# Provide env vars before importing app
with patch.dict(
    "os.environ",
    {
        "DATABASE_URL": "postgresql://test:test@localhost:5432/test_db",
        "FRONTEND_ORIGIN": "http://localhost:5173",
    },
):
    from app.main import app
    from app.core.database import get_db


def override_db_ok():
    mock_db = MagicMock()
    mock_db.execute.return_value = None
    yield mock_db


def override_db_error():
    raise RuntimeError("db exploded")
    yield  # make it a generator


client = TestClient(app, raise_server_exceptions=False)


def test_health_check():
    app.dependency_overrides[get_db] = override_db_ok
    response = client.get("/api/health")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


def test_404_returns_json_error():
    response = client.get("/api/nonexistent")
    assert response.status_code == 404
    assert "error" in response.json()


def test_unhandled_exception_returns_500():
    app.dependency_overrides[get_db] = override_db_error
    response = client.get("/api/health")
    app.dependency_overrides.clear()

    assert response.status_code == 500
    assert response.json()["error"] == "Internal server error"
