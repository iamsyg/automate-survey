from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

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
from fastapi import HTTPException
from app.models.respondent import Respondent, RespondentGroup, RespondentGroupMember, RespondentStatus

client = TestClient(app, raise_server_exceptions=False)
NOW = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)


def make_respondent(**kwargs):
    defaults = dict(
        id=1, survey_id=1, full_name="Alice", phone_number="+911234567890",
        email=None, preferred_language="en", status=RespondentStatus.active,
        created_at=NOW, updated_at=NOW,
    )
    defaults.update(kwargs)
    r = MagicMock(spec=Respondent)
    for k, v in defaults.items():
        setattr(r, k, v)
    return r


def make_group(**kwargs):
    defaults = dict(
        id=1, survey_id=1, group_name="Household A",
        description=None, created_at=NOW, members=[],
    )
    defaults.update(kwargs)
    g = MagicMock(spec=RespondentGroup)
    for k, v in defaults.items():
        setattr(g, k, v)
    return g


def db_override():
    yield MagicMock()


# --- POST /api/surveys/{id}/respondents ---

def test_create_respondent():
    app.dependency_overrides[get_db] = db_override
    r = make_respondent()
    with patch("app.services.respondent_service.create_respondent", return_value=r):
        resp = client.post("/api/surveys/1/respondents", json={
            "full_name": "Alice", "phone_number": "+911234567890"
        })
    app.dependency_overrides.clear()
    assert resp.status_code == 201
    assert resp.json()["full_name"] == "Alice"


def test_create_respondent_missing_name():
    app.dependency_overrides[get_db] = db_override
    resp = client.post("/api/surveys/1/respondents", json={"phone_number": "+911234567890"})
    app.dependency_overrides.clear()
    assert resp.status_code == 422


def test_create_respondent_survey_not_found():
    app.dependency_overrides[get_db] = db_override
    with patch(
        "app.services.respondent_service.create_respondent",
        side_effect=HTTPException(status_code=404, detail="Survey 99 not found"),
    ):
        resp = client.post("/api/surveys/99/respondents", json={
            "full_name": "Bob", "phone_number": "+910000000000"
        })
    app.dependency_overrides.clear()
    assert resp.status_code == 404


# --- GET /api/surveys/{id}/respondents ---

def test_list_respondents():
    app.dependency_overrides[get_db] = db_override
    with patch("app.services.respondent_service.list_respondents", return_value=[make_respondent()]):
        resp = client.get("/api/surveys/1/respondents")
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert len(resp.json()) == 1


# --- PATCH /api/respondents/{id} ---

def test_update_respondent():
    app.dependency_overrides[get_db] = db_override
    updated = make_respondent(full_name="Alice Updated")
    with patch("app.services.respondent_service.update_respondent", return_value=updated):
        resp = client.patch("/api/respondents/1", json={"full_name": "Alice Updated"})
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Alice Updated"


# --- DELETE /api/respondents/{id} ---

def test_delete_respondent():
    app.dependency_overrides[get_db] = db_override
    with patch("app.services.respondent_service.delete_respondent", return_value=None):
        resp = client.delete("/api/respondents/1")
    app.dependency_overrides.clear()
    assert resp.status_code == 204


# --- POST /api/surveys/{id}/groups ---

def test_create_group():
    app.dependency_overrides[get_db] = db_override
    g = make_group()
    with patch("app.services.respondent_service.create_group", return_value=g):
        resp = client.post("/api/surveys/1/groups", json={"group_name": "Household A"})
    app.dependency_overrides.clear()
    assert resp.status_code == 201
    assert resp.json()["group_name"] == "Household A"


# --- GET /api/surveys/{id}/groups ---

def test_list_groups():
    app.dependency_overrides[get_db] = db_override
    with patch("app.services.respondent_service.list_groups", return_value=[make_group()]):
        resp = client.get("/api/surveys/1/groups")
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert len(resp.json()) == 1


# --- POST /api/groups/{id}/respondents ---

def test_add_member_to_group():
    app.dependency_overrides[get_db] = db_override
    g = make_group()
    with patch("app.services.respondent_service.add_member_to_group", return_value=g):
        resp = client.post("/api/groups/1/respondents", json={"respondent_id": 1, "is_primary": True})
    app.dependency_overrides.clear()
    assert resp.status_code == 201


def test_add_member_duplicate():
    app.dependency_overrides[get_db] = db_override
    with patch(
        "app.services.respondent_service.add_member_to_group",
        side_effect=HTTPException(status_code=409, detail="Respondent is already a member of this group."),
    ):
        resp = client.post("/api/groups/1/respondents", json={"respondent_id": 1})
    app.dependency_overrides.clear()
    assert resp.status_code == 409


# --- GET /api/groups/{id}/respondents ---

def test_list_group_members():
    app.dependency_overrides[get_db] = db_override
    with patch("app.services.respondent_service.list_group_members", return_value=make_group()):
        resp = client.get("/api/groups/1/respondents")
    app.dependency_overrides.clear()
    assert resp.status_code == 200
