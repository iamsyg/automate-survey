from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.call import CallCreate, CallResponse
from app.services import call_service

router = APIRouter(tags=["calls"])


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


@router.post("/api/calls/{call_id}/cancel", response_model=CallResponse)
def cancel_call(call_id: int, db: Session = Depends(get_db)):
    return call_service.cancel_call(db, call_id)
