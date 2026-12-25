import pytest
from unittest.mock import patch, MagicMock

with patch.dict(
    "os.environ",
    {
        "DATABASE_URL": "postgresql://test:test@localhost:5432/test_db",
        "FRONTEND_ORIGIN": "http://localhost:5173",
    },
):
    from app.main import app
    from app.core.database import get_db

from fastapi.testclient import TestClient
from app.models.survey import Survey, SurveyType, SurveyStatus
from datetime import datetime, timezone

client = TestClient(app, raise_server_exceptions=False)

NOW = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)


def make_survey(**kwargs):
    defaults = dict(
        id=1,
        name="Test Survey",
        description="A test",
        survey_type=SurveyType.household,
        status=SurveyStatus.draft,
        default_language="en",
        created_at=NOW,
        updated_at=NOW,
    )
    defaults.update(kwargs)
    s = MagicMock(spec=Survey)
    for k, v in defaults.items():
        setattr(s, k, v)
    return s


# --- POST /api/surveys ---

def test_create_survey():
    mock_db = MagicMock()
    survey = make_survey()

    def override():
        yield mock_db

    app.dependency_overrides[get_db] = override

    with patch("app.services.survey_service.create_survey", return_value=survey):
        response = client.post(
            "/api/surveys",
            json={"name": "Test Survey", "survey_type": "household"},
        )

    app.dependency_overrides.clear()
    assert response.status_code == 201
    assert response.json()["name"] == "Test Survey"


def test_create_survey_missing_name():
    mock_db = MagicMock()

    def override():
        yield mock_db

    app.dependency_overrides[get_db] = override
    response = client.post("/api/surveys", json={"survey_type": "household"})
    app.dependency_overrides.clear()
    assert response.status_code == 422


# --- GET /api/surveys ---

def test_list_surveys():
    mock_db = MagicMock()
    survey = make_survey()

    def override():
        yield mock_db

    app.dependency_overrides[get_db] = override

    with patch(
        "app.services.survey_service.get_surveys",
        return_value={"items": [survey], "total": 1, "page": 1, "page_size": 20, "pages": 1},
    ):
        response = client.get("/api/surveys")

    app.dependency_overrides.clear()
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1


# --- GET /api/surveys/{id} ---

def test_get_survey():
    mock_db = MagicMock()
    survey = make_survey()

    def override():
        yield mock_db

    app.dependency_overrides[get_db] = override

    with patch("app.services.survey_service.get_survey", return_value=survey):
        response = client.get("/api/surveys/1")

    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_get_survey_not_found():
    from fastapi import HTTPException
    mock_db = MagicMock()

    def override():
        yield mock_db

    app.dependency_overrides[get_db] = override

    with patch(
        "app.services.survey_service.get_survey",
        side_effect=HTTPException(status_code=404, detail="Survey 99 not found"),
    ):
        response = client.get("/api/surveys/99")

    app.dependency_overrides.clear()
    assert response.status_code == 404
    assert "error" in response.json()


# --- PATCH /api/surveys/{id} ---

def test_update_survey():
    mock_db = MagicMock()
    updated = make_survey(name="Updated Survey")

    def override():
        yield mock_db

    app.dependency_overrides[get_db] = override

    with patch("app.services.survey_service.update_survey", return_value=updated):
        response = client.patch("/api/surveys/1", json={"name": "Updated Survey"})

    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Survey"


# --- DELETE /api/surveys/{id} ---

def test_delete_survey():
    mock_db = MagicMock()

    def override():
        yield mock_db

    app.dependency_overrides[get_db] = override

    with patch("app.services.survey_service.delete_survey", return_value=None):
        response = client.delete("/api/surveys/1")

    app.dependency_overrides.clear()
    assert response.status_code == 204
