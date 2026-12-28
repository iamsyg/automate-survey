from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.response import ResponseCorrectionCreate, SurveyResponseListOut, SurveyResponseOut
from app.services import response_service

router = APIRouter(tags=["responses"])


@router.get("/api/surveys/{survey_id}/responses", response_model=SurveyResponseListOut)
def list_survey_responses(
    survey_id: int,
    respondent_id: int | None = Query(default=None, gt=0),
    call_session_id: int | None = Query(default=None, gt=0),
    question_key: str | None = Query(default=None, min_length=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return response_service.list_responses(
        db, survey_id, respondent_id, call_session_id, question_key, page, page_size
    )


@router.get("/api/responses/{response_id}", response_model=SurveyResponseOut)
def get_response(response_id: int, db: Session = Depends(get_db)):
    return response_service.get_response(db, response_id)


@router.patch("/api/responses/{response_id}/correct", response_model=SurveyResponseOut)
def correct_response(
    response_id: int,
    data: ResponseCorrectionCreate,
    db: Session = Depends(get_db),
):
    return response_service.correct_response(
        db, response_id, data.corrected_value.model_dump(), data.note
    )
