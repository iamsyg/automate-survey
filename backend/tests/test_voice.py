from unittest.mock import MagicMock, patch
from datetime import datetime, timezone
import pytest

with patch.dict(
    "os.environ",
    {
        "DATABASE_URL": "postgresql://test:test@localhost:5432/test_db",
        "FRONTEND_ORIGIN": "http://localhost:5173",
        "SARVAM_API_KEY": "",
    },
):
    from app.main import app
    from app.core.database import get_db

from fastapi.testclient import TestClient
from fastapi import HTTPException
from app.models.voice_session import (
    ConversationState, VoiceSession, VoiceSessionStatus,
    ConversationMessage, MessageRole,
)

client = TestClient(app, raise_server_exceptions=False)
NOW = datetime(2026, 12, 26, 12, 0, 0, tzinfo=timezone.utc)


def make_session(**kwargs):
    defaults = dict(
        id=1, survey_id=1, questionnaire_id=1, language="en-IN",
        state=ConversationState.INITIAL_GREETING,
        current_question_index=0, status=VoiceSessionStatus.active, call_session_id=None,
        created_at=NOW, updated_at=NOW, messages=[],
    )
    defaults.update(kwargs)
    s = MagicMock(spec=VoiceSession)
    for k, v in defaults.items():
        setattr(s, k, v)
    return s


def make_message(content="Hello!", role=MessageRole.agent):
    m = MagicMock(spec=ConversationMessage)
    m.id = 1
    m.role = role
    m.content = content
    m.question_key = None
    m.created_at = NOW
    return m


def db_override():
    yield MagicMock()


# ── POST /api/voice/sessions ──────────────────────────────────────────────────

def test_create_voice_session():
    app.dependency_overrides[get_db] = db_override
    session = make_session(messages=[make_message()])

    with patch("app.services.voice_service.create_voice_session", return_value=session), \
         patch("app.services.voice_service.get_initial_agent_text", return_value="Hello!"), \
         patch("app.api.voice.ConversationMessage", return_value=make_message()):
        resp = client.post("/api/voice/sessions", json={"survey_id": 1})

    app.dependency_overrides.clear()
    assert resp.status_code == 201
    data = resp.json()
    assert data["survey_id"] == 1
    assert data["state"] == "INITIAL_GREETING"


def test_create_voice_session_survey_not_found():
    app.dependency_overrides[get_db] = db_override
    with patch(
        "app.services.voice_service.create_voice_session",
        side_effect=HTTPException(status_code=404, detail="Survey 99 not found"),
    ):
        resp = client.post("/api/voice/sessions", json={"survey_id": 99})
    app.dependency_overrides.clear()
    assert resp.status_code == 404


# ── GET /api/voice/sessions/{id} ─────────────────────────────────────────────

def test_get_voice_session():
    app.dependency_overrides[get_db] = db_override
    session = make_session(messages=[make_message()])
    with patch("app.services.voice_service.get_voice_session", return_value=session):
        resp = client.get("/api/voice/sessions/1")
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert resp.json()["id"] == 1


def test_get_voice_session_not_found():
    app.dependency_overrides[get_db] = db_override
    with patch(
        "app.services.voice_service.get_voice_session",
        side_effect=HTTPException(status_code=404, detail="Not found"),
    ):
        resp = client.get("/api/voice/sessions/99")
    app.dependency_overrides.clear()
    assert resp.status_code == 404


# ── POST /api/voice/sessions/{id}/text ───────────────────────────────────────

def test_text_turn_no_api_key():
    """Without SARVAM_API_KEY the turn returns an error field, not HTTP 500."""
    app.dependency_overrides[get_db] = db_override
    session = make_session()
    with patch("app.services.voice_service.get_voice_session", return_value=session), \
         patch("app.services.voice_service.process_turn", return_value={
             "state": "LANGUAGE_SELECTION",
             "agent_text": "",
             "agent_audio": None,
             "transcript": "hello",
             "completed": False,
             "error": "SARVAM_API_KEY is not set.",
         }):
        resp = client.post("/api/voice/sessions/1/text", json={"text": "hello"})
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert resp.json()["error"] is not None


def test_text_turn_success():
    app.dependency_overrides[get_db] = db_override
    session = make_session()
    with patch("app.services.voice_service.get_voice_session", return_value=session), \
         patch("app.services.voice_service.process_turn", return_value={
             "state": "LANGUAGE_SELECTION",
             "agent_text": "Which language?",
             "agent_audio": b"fakeaudio",
             "transcript": "hello",
             "completed": False,
             "error": None,
         }):
        resp = client.post("/api/voice/sessions/1/text", json={"text": "hello"})
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    data = resp.json()
    assert data["agent_text"] == "Which language?"
    assert data["agent_audio_b64"] is not None
    assert data["error"] is None


# ── State machine unit tests ──────────────────────────────────────────────────

def test_detect_language_hindi():
    from app.services.voice_service import _detect_language
    assert _detect_language("I want hindi") == "hi-IN"


def test_detect_language_english():
    from app.services.voice_service import _detect_language
    assert _detect_language("english please") == "en-IN"


def test_detect_language_default():
    from app.services.voice_service import _detect_language
    assert _detect_language("whatever") == "en-IN"


@pytest.mark.parametrize(
    ("selection", "language_code", "label"),
    [
        ("English, please", "en-IN", "English"),
        ("Hindi, please", "hi-IN", "Hindi"),
        ("I prefer Hinglish", "en-IN", "Hinglish"),
    ],
)
def test_language_selection_turn(selection, language_code, label):
    from app.services.voice_service import _advance_state

    session = make_session(state=ConversationState.LANGUAGE_SELECTION)
    prompt = _advance_state(MagicMock(), session, selection)

    assert session.language == language_code
    assert session.state == ConversationState.PURPOSE_AND_CONSENT
    expected = {"English": "continue in English", "Hindi": "हिंदी में", "Hinglish": "Hinglish mein"}
    assert expected[label] in prompt


def test_hinglish_conversation_advances_through_consent_and_answer_confirmation():
    from app.services.voice_service import _advance_state

    db = MagicMock()
    session = make_session(state=ConversationState.LANGUAGE_SELECTION)

    language_prompt = _advance_state(db, session, "Hinglish please")
    assert "Hinglish mein" in language_prompt
    assert session.language == "en-IN"

    def ask_first_question(*_args):
        session.state = ConversationState.ANSWER_CAPTURE
        return "Aapka naam kya hai?"

    with patch(
        "app.services.voice_service._ask_next_question",
        side_effect=ask_first_question,
    ):
        question_prompt = _advance_state(db, session, "haan")
    assert question_prompt == "Aapka naam kya hai?"
    assert session.state == ConversationState.ANSWER_CAPTURE

    first_question = MagicMock(question_text="What is your name?")
    second_question = MagicMock(question_text="How old are you?")
    with patch(
        "app.services.voice_service._current_question",
        side_effect=[first_question, second_question],
    ), patch(
        "app.services.voice_service._build_confirmation",
        return_value="Aapne Ravi kaha, is that correct?",
    ):
        confirmation_prompt = _advance_state(db, session, "Mera naam Ravi hai")
    assert confirmation_prompt == "Aapne Ravi kaha, is that correct?"
    assert session.state == ConversationState.ANSWER_CONFIRMATION

    with patch(
        "app.services.voice_service._current_question",
        return_value=second_question,
    ), patch(
        "app.services.voice_service._ask_next_question",
        return_value="Next survey question",
    ):
        next_prompt = _advance_state(db, session, "haan")
    assert next_prompt == "Next survey question"
    assert session.current_question_index == 1
    assert session.state == ConversationState.ANSWER_CAPTURE


def test_is_affirmative_yes():
    from app.services.voice_service import _is_affirmative
    assert _is_affirmative("yes") is True
    assert _is_affirmative("Yeah sure") is True
    assert _is_affirmative("haan") is True


def test_is_affirmative_no():
    from app.services.voice_service import _is_affirmative
    assert _is_affirmative("no") is False
    assert _is_affirmative("nope") is False
