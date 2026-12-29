from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.call import CallStatus
from app.models.respondent import Respondent, RespondentGroup
from app.models.survey import Survey
from app.models.voice_session import ConversationMessage, MessageRole, VoiceSession
from app.services import call_service, voice_service

router = APIRouter(prefix="/api/browser-sessions", tags=["browser sessions"])


class BrowserInvitationOut(BaseModel):
    id: int
    survey_id: int
    survey_name: str
    respondent_label: str
    scheduled_at: datetime
    status: str
    voice_session_id: int | None


class AcceptBrowserSessionOut(BaseModel):
    session_id: int


@router.get("/{token}", response_model=BrowserInvitationOut)
def get_invitation(token: str, db: Session = Depends(get_db)):
    call = call_service.get_by_invite_token(db, token)
    survey = db.get(Survey, call.survey_id)
    if call.respondent_id is not None:
        respondent = db.get(Respondent, call.respondent_id)
        label = respondent.full_name if respondent else "Respondent"
    else:
        group = db.get(RespondentGroup, call.respondent_group_id)
        label = group.group_name if group else "Respondent group"
    session_id = db.execute(
        select(VoiceSession.id).where(VoiceSession.call_session_id == call.id)
    ).scalar_one_or_none()
    return {
        "id": call.id,
        "survey_id": call.survey_id,
        "survey_name": survey.name if survey else "Survey",
        "respondent_label": label,
        "scheduled_at": call.scheduled_at,
        "status": call.status,
        "voice_session_id": session_id,
    }


@router.post("/{token}/accept", response_model=AcceptBrowserSessionOut)
def accept_invitation(token: str, db: Session = Depends(get_db)):
    call = call_service.get_by_invite_token(db, token, lock=True)
    if call.status != CallStatus.available:
        raise HTTPException(status_code=409, detail="This browser session is not available to accept.")

    call.status = CallStatus.accepted
    db.commit()
    try:
        session = voice_service.create_voice_session(db, call.survey_id, call_session_id=call.id)
        greeting = voice_service.get_initial_agent_text(session)
        db.add(ConversationMessage(session_id=session.id, role=MessageRole.agent, content=greeting))
        db.commit()
        return {"session_id": session.id}
    except Exception:
        call.status = CallStatus.failed
        call.failure_reason = "Could not create the browser voice session."
        call.completed_at = datetime.now(timezone.utc)
        from app.services.clarification_service import cancel_for_call
        cancel_for_call(db, call.id, "Could not create the follow-up voice session.")
        db.commit()
        raise


@router.post("/{token}/decline", status_code=status.HTTP_204_NO_CONTENT)
def decline_invitation(token: str, db: Session = Depends(get_db)):
    call = call_service.get_by_invite_token(db, token, lock=True)
    if call.status != CallStatus.available:
        raise HTTPException(status_code=409, detail="This browser session is not available to decline.")
    call.status = CallStatus.declined
    call.completed_at = datetime.now(timezone.utc)
    from app.services.clarification_service import cancel_for_call
    cancel_for_call(db, call.id, "The respondent declined the follow-up session.")
    db.commit()
