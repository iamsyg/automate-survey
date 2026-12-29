from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.call import CallStatus
from app.services import call_service


@pytest.fixture
def workflow(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def override():
        with factory() as db:
            yield db

    def unavailable(*args, **kwargs):
        raise RuntimeError("Provider disabled for synthetic tests")

    from app.services import response_service, voice_service
    monkeypatch.setattr(voice_service, "generate_response", unavailable)
    monkeypatch.setattr(voice_service, "text_to_speech", unavailable)
    monkeypatch.setattr(response_service, "generate_response", unavailable)
    # Speech synthesis is optional for text turns.
    from app.integrations.sarvam import SarvamError
    def no_audio(*args, **kwargs):
        raise SarvamError("Provider disabled")
    monkeypatch.setattr(voice_service, "text_to_speech", no_audio)
    app.dependency_overrides[get_db] = override
    try:
        yield TestClient(app), factory
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def create_survey(client):
    response = client.post("/api/surveys", json={"name": "Synthetic housing survey"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_survey_respondents_groups_and_questionnaire(workflow):
    client, _ = workflow
    survey = create_survey(client)
    assert client.patch(f"/api/surveys/{survey}", json={"status": "active"}).status_code == 200
    person = client.post(f"/api/surveys/{survey}/respondents", json={"full_name": "Synthetic Alice"})
    assert person.status_code == 201, person.text
    assert person.json()["phone_number"] is None
    group = client.post(f"/api/surveys/{survey}/groups", json={"group_name": "Synthetic group"})
    assert group.status_code == 201
    group_id = group.json()["id"]
    member = {"respondent_id": person.json()["id"], "is_primary": True}
    assert client.post(f"/api/groups/{group_id}/respondents", json=member).status_code == 201
    assert client.post(f"/api/groups/{group_id}/respondents", json=member).status_code == 409
    questionnaire = client.get(f"/api/surveys/{survey}/questionnaire")
    assert questionnaire.status_code == 200
    assert [q["display_order"] for q in questionnaire.json()["questions"]] == [1, 2, 3, 4]
    assert client.post("/api/surveys", json={"name": ""}).status_code == 422


def test_browser_collection_reconciliation_clarification_and_review(workflow):
    client, factory = workflow
    survey = create_survey(client)
    people = [client.post(f"/api/surveys/{survey}/respondents", json={"full_name": name}).json()["id"]
              for name in ("Synthetic Alice", "Synthetic Bob")]
    questions = client.get(f"/api/surveys/{survey}/questionnaire").json()["questions"]
    age = next(q for q in questions if q["question_key"] == "respondent_age")
    rule = client.post(f"/api/surveys/{survey}/reconciliation/rules",
                       json={"question_id": age["id"], "respondent_ids": people})
    assert rule.status_code == 201, rule.text

    def schedule(person):
        response = client.post("/api/calls", json={"survey_id": survey, "respondent_id": person,
            "call_type": "survey", "scheduled_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()})
        assert response.status_code == 201, response.text
        call = response.json()
        with factory() as db:
            from app.models.call import CallSession
            db.get(CallSession, call["id"]).scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            db.commit()
        return call

    def collect(call, answers):
        token = call["invite_token"]
        accepted = client.post(f"/api/browser-sessions/{token}/accept")
        assert accepted.status_code == 200, accepted.text
        assert client.post(f"/api/browser-sessions/{token}/accept").status_code == 409
        session_id = accepted.json()["session_id"]
        for answer in answers:
            turn = client.post(f"/api/voice/sessions/{session_id}/text",
                               json={"text": answer, "invite_token": token})
            assert turn.status_code == 200, turn.text
            assert not turn.json()["error"], turn.json()
        assert turn.json()["completed"]

    calls = [schedule(person) for person in people]
    assert call_service.process_due_browser_sessions(factory) == 2
    assert call_service.process_due_browser_sessions(factory) == 0
    for call, age_value in zip(calls, ("32", "35")):
        collect(call, ["hello", "English", "yes", "Housing", "yes", age_value, "yes", "yes", "yes", "Email", "yes"])

    results = client.get(f"/api/surveys/{survey}/reconciliation").json()["items"]
    result = next(item for item in results if item["question_id"] == age["id"])
    assert result["status"] == "needs_clarification"
    created = client.post(f"/api/reconciliation/{result['id']}/clarifications", json={"respondent_id": people[1]})
    assert created.status_code == 201, created.text
    clarification = created.json()
    assert client.post(f"/api/reconciliation/{result['id']}/clarifications",
                       json={"respondent_id": people[1]}).status_code == 409
    scheduled = client.post(f"/api/clarifications/{clarification['id']}/schedule",
                            json={"scheduled_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()})
    assert scheduled.status_code == 200, scheduled.text
    followup = scheduled.json()
    with factory() as db:
        from app.models.call import CallSession
        db.get(CallSession, followup["call_session_id"]).scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    call_service.process_due_browser_sessions(factory)
    collect(followup, ["hello", "English", "yes", "32", "yes"])

    detail = client.get(f"/api/reviews/{survey}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["summary"]["response_count"] == 9
    assert detail.json()["clarifications"][0]["answer_response_id"] is not None
    assert detail.json()["records"]["items"][0]["transcript"]
    decision = client.patch(f"/api/reviews/{survey}", json={
        "status": "reviewed", "note": "Evidence reviewed", "call_session_id": calls[0]["id"]})
    assert decision.status_code == 200, decision.text
    updated = client.get(f"/api/reviews/{survey}").json()
    assert updated["audit"]["items"][0]["note"] == "Evidence reviewed"
    assert updated["summary"]["reviewed_records"] == 1
    assert updated["summary"]["response_count"] == 9
    response_id = result["compared_values"][0]["response_id"]
    original = client.get(f"/api/responses/{response_id}").json()
    invalid = client.patch(f"/api/responses/{response_id}/correct",
                           json={"corrected_value": {"value": 999}})
    assert invalid.status_code == 422
    corrected = client.patch(f"/api/responses/{response_id}/correct",
                             json={"corrected_value": {"value": 33}, "note": "Synthetic correction"})
    assert corrected.status_code == 200
    assert corrected.json()["raw_transcript"] == original["raw_transcript"]
    assert corrected.json()["corrections"][0]["previous_value"] == original["confirmed_value"]


def test_decline_cancel_stop_and_cross_survey_review(workflow):
    client, factory = workflow
    survey = create_survey(client)
    person = client.post(f"/api/surveys/{survey}/respondents", json={"full_name": "Synthetic"}).json()["id"]
    opted_out = client.post(f"/api/surveys/{survey}/respondents",
                            json={"full_name": "Synthetic opt-out", "status": "opted_out"}).json()["id"]
    assert client.post("/api/calls", json={"survey_id": survey, "respondent_id": opted_out,
        "scheduled_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()}).status_code == 409

    def schedule():
        return client.post("/api/calls", json={"survey_id": survey, "respondent_id": person,
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()}).json()

    cancelled = schedule()
    assert client.post(f"/api/calls/{cancelled['id']}/cancel").status_code == 200
    declined = schedule()
    with factory() as db:
        from app.models.call import CallSession
        db.get(CallSession, declined["id"]).status = CallStatus.available
        db.commit()
    assert client.post(f"/api/browser-sessions/{declined['invite_token']}/decline").status_code == 204
    stopped = schedule()
    with factory() as db:
        from app.models.call import CallSession
        db.get(CallSession, stopped["id"]).status = CallStatus.available
        db.commit()
    token = stopped["invite_token"]
    session_id = client.post(f"/api/browser-sessions/{token}/accept").json()["session_id"]
    assert client.post(f"/api/voice/sessions/{session_id}/stop", params={"invite_token": token}).status_code == 200
    assert client.get(f"/api/calls/{stopped['id']}").json()["status"] == "stopped"
    other = create_survey(client)
    assert client.patch(f"/api/reviews/{other}", json={
        "status": "reviewed", "call_session_id": stopped["id"]}).status_code == 404
