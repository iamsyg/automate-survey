from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.schemas.call import CallCreate, CallResponse
from app.services import call_service
from app.models.voice_session import VoiceSession

router = APIRouter(tags=["calls"])


class TranscriptMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    created_at: datetime


@router.post("/api/calls", response_model=CallResponse, status_code=status.HTTP_201_CREATED)
def create_call(data: CallCreate, db: Session = Depends(get_db)):
    return call_service.create_call(db, data)


@router.get("/api/calls", response_model=list[CallResponse])
def list_calls(
    survey_id: int | None = Query(default=None, gt=0),
    respondent_id: int | None = Query(default=None, gt=0),
    respondent_group_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    return call_service.list_calls(db, survey_id, respondent_id, respondent_group_id)


@router.get("/api/calls/{call_id}", response_model=CallResponse)
def get_call(call_id: int, db: Session = Depends(get_db)):
    return call_service.get_call(db, call_id)


@router.get("/api/calls/{call_id}/transcript", response_model=list[TranscriptMessageResponse])
def get_call_transcript(call_id: int, db: Session = Depends(get_db)):
    call_service.get_call(db, call_id)
    session = db.execute(
        select(VoiceSession)
        .where(VoiceSession.call_session_id == call_id)
        .options(selectinload(VoiceSession.messages))
        .order_by(VoiceSession.id.desc())
    ).scalars().first()
    return session.messages if session else []


@router.post("/api/calls/{call_id}/cancel", response_model=CallResponse)
def cancel_call(call_id: int, db: Session = Depends(get_db)):
    return call_service.cancel_call(db, call_id)
