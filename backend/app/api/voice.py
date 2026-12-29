"""
Voice API — REST + WebSocket endpoints for browser-based voice sessions.

REST:
  POST   /api/voice/sessions            — create a new voice session
  GET    /api/voice/sessions/{id}       — get session state + messages
  POST   /api/voice/sessions/{id}/text  — send a text turn (testing without mic)

WebSocket:
  WS /api/voice/sessions/{id}/ws        — real-time voice conversation
    Client → server: binary audio frame (WAV bytes)
    Server → client: JSON { agent_text, agent_audio_b64, state, transcript, completed, error }
"""

import base64
import json
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy import update
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.database import get_db
from app.core.languages import LANGUAGES
from app.models.voice_session import (
    ConversationMessage,
    ConversationState,
    MessageRole,
    VoiceSession,
)
from app.models.call import CallSession, CallStatus
from app.services import voice_service
from app.integrations.sarvam import text_to_speech

router = APIRouter(prefix="/api/voice", tags=["voice"])


# ── REST schemas ─────────────────────────────────────────────────────────────

class CreateSessionRequest(BaseModel):
    survey_id: int


class TextTurnRequest(BaseModel):
    text: str
    invite_token: str | None = None


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    english_text: str | None = None
    question_key: str | None
    created_at: str

    model_config = {"from_attributes": True}


class SessionOut(BaseModel):
    id: int
    survey_id: int
    questionnaire_id: int
    call_session_id: int | None
    language: str
    state: str
    current_question_index: int
    status: str
    created_at: str
    messages: list[MessageOut]

    model_config = {"from_attributes": True}


# ── REST endpoints ────────────────────────────────────────────────────────────

@router.get("/languages")
def list_languages():
    return [{"code": code, "name": name, "native_name": native} for code, name, native in LANGUAGES]


@router.post("/sessions", response_model=SessionOut, status_code=201)
def create_session(data: CreateSessionRequest, db: Session = Depends(get_db)):
    session = voice_service.create_voice_session(db, data.survey_id)
    # Return initial greeting as the first agent message
    greeting = voice_service.get_initial_agent_text(session)
    msg = ConversationMessage(
        session_id=session.id,
        role=MessageRole.agent,
        content=greeting,
    )
    db.add(msg)
    db.commit()
    db.refresh(session)
    return _session_out(session)


@router.get("/sessions/{session_id}", response_model=SessionOut)
def get_session(session_id: int, invite_token: str | None = Query(default=None), db: Session = Depends(get_db)):
    session = voice_service.get_voice_session(db, session_id)
    _validate_invite_access(db, session, invite_token)
    return _session_out(session)


@router.post("/sessions/{session_id}/stop", response_model=SessionOut)
def stop_session(session_id: int, invite_token: str | None = Query(default=None), db: Session = Depends(get_db)):
    session = voice_service.get_voice_session(db, session_id)
    _validate_invite_access(db, session, invite_token)
    session = voice_service.stop_voice_session(db, session_id)
    return _session_out(session)


@router.post("/sessions/{session_id}/text")
def text_turn(session_id: int, data: TextTurnRequest, db: Session = Depends(get_db)):
    """Process a text-based turn. Useful for testing without a microphone."""
    session = voice_service.get_voice_session(db, session_id)
    _validate_invite_access(db, session, data.invite_token)
    result = voice_service.process_turn(db, session, audio_bytes=None, text_input=data.text)
    audio_b64 = base64.b64encode(result["agent_audio"]).decode() if result.get("agent_audio") else None
    return {
        "state": result["state"],
        "agent_text": result["agent_text"],
        "agent_audio_b64": audio_b64,
        "transcript": result["transcript"],
        "completed": result["completed"],
        "error": result["error"],
        "retryable": result.get("retryable", False),
        "language": result.get("language"),
    }


# ── WebSocket endpoint ────────────────────────────────────────────────────────

@router.websocket("/sessions/{session_id}/ws")
async def voice_websocket(
    session_id: int,
    websocket: WebSocket,
    invite_token: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    await websocket.accept()
    session = None
    try:
        session = voice_service.get_voice_session(db, session_id)
        _validate_invite_access(db, session, invite_token)
        if session.call_session_id is not None:
            call = db.get(CallSession, session.call_session_id)
            if call is None or call.status != CallStatus.accepted:
                await websocket.close(code=1008)
                return
            claimed = db.execute(update(CallSession).where(
                CallSession.id == call.id, CallSession.status == CallStatus.accepted
            ).values(status=CallStatus.in_progress, started_at=datetime.now(timezone.utc)))
            if claimed.rowcount != 1:
                db.rollback()
                await websocket.close(code=1008)
                return
            db.commit()

        # Speak the stored opening greeting as soon as the browser connects. The
        # first respondent turn should be the language choice, not a hello prompt.
        if session.state == ConversationState.INITIAL_GREETING:
            greeting = voice_service.get_initial_agent_text(session)
            session.state = ConversationState.LANGUAGE_SELECTION
            db.commit()
            greeting_audio = None
            try:
                greeting_audio = base64.b64encode(
                    await run_in_threadpool(text_to_speech, greeting, session.language)
                ).decode()
            except Exception:
                # Keep the greeting visible even if TTS is temporarily unavailable.
                pass
            await websocket.send_text(json.dumps({
                "state": session.state,
                "agent_text": greeting,
                "agent_audio_b64": greeting_audio,
                "transcript": None,
                "completed": False,
                "error": None,
            }))

        while True:
            # Receive audio bytes from client
            data = await websocket.receive()

            audio_bytes: bytes | None = None
            text_input: str | None = None

            if "bytes" in data and data["bytes"]:
                audio_bytes = data["bytes"]
            elif "text" in data and data["text"]:
                # Allow text fallback over WebSocket too
                try:
                    payload = json.loads(data["text"])
                    text_input = payload.get("text")
                except Exception:
                    text_input = data["text"]

            if not audio_bytes and not text_input:
                continue

            # Reload session to get latest state
            session = voice_service.get_voice_session(db, session_id)

            if session.state == ConversationState.COMPLETED:
                await websocket.send_text(json.dumps({
                    "state": session.state,
                    "agent_text": "This session is already completed.",
                    "agent_audio_b64": None,
                    "transcript": None,
                    "completed": True,
                    "error": None,
                }))
                break

            result = await run_in_threadpool(voice_service.process_turn, db, session, audio_bytes, text_input)
            audio_b64 = (
                base64.b64encode(result["agent_audio"]).decode()
                if result.get("agent_audio")
                else None
            )

            await websocket.send_text(json.dumps({
                "state": result["state"],
                "agent_text": result["agent_text"],
                "agent_audio_b64": audio_b64,
                "transcript": result["transcript"],
                "completed": result["completed"],
                "error": result["error"],
                "retryable": result.get("retryable", False),
                "language": result.get("language"),
            }))

            if result["completed"] or (result["error"] and not result.get("retryable")):
                if session.call_session_id is not None:
                    call = db.get(CallSession, session.call_session_id)
                    if call and call.status == CallStatus.in_progress:
                        call.status = (CallStatus.failed if result["error"] else
                                       CallStatus.stopped if session.status.value == "abandoned" else CallStatus.completed)
                        call.failure_reason = result["error"]
                        call.completed_at = datetime.now(timezone.utc)
                        from app.services.clarification_service import finish_for_call
                        finish_for_call(db, call.id)
                        db.commit()
                break

    except WebSocketDisconnect:
        if session is not None and session.call_session_id is not None:
            call = db.get(CallSession, session.call_session_id)
            if call and call.status in {CallStatus.accepted, CallStatus.in_progress}:
                call.status = CallStatus.failed
                call.failure_reason = "The respondent browser session disconnected unexpectedly."
                call.completed_at = datetime.now(timezone.utc)
                from app.services.clarification_service import finish_for_call
                finish_for_call(db, call.id)
                db.commit()
    except Exception:
        try:
            await websocket.send_text(json.dumps({"error": "Voice session could not be processed.", "completed": False}))
        except Exception:
            pass


def _validate_invite_access(db: Session, session: VoiceSession, invite_token: str | None) -> None:
    if session.call_session_id is None:
        return
    call = db.get(CallSession, session.call_session_id)
    if call is None or invite_token is None or not secrets.compare_digest(call.invite_token, invite_token):
        raise HTTPException(status_code=403, detail="A valid browser invitation token is required.")


# ── Helper ────────────────────────────────────────────────────────────────────

def _session_out(session: VoiceSession) -> dict:
    return {
        "id": session.id,
        "survey_id": session.survey_id,
        "questionnaire_id": session.questionnaire_id,
        "call_session_id": session.call_session_id,
        "language": session.language,
        "state": session.state,
        "current_question_index": session.current_question_index,
        "status": session.status,
        "created_at": session.created_at.isoformat(),
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "english_text": m.english_text,
                "question_key": m.question_key,
                "created_at": m.created_at.isoformat(),
            }
            for m in session.messages
        ],
    }
