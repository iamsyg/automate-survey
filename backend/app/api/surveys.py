from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.survey import SurveyCreate, SurveyUpdate, SurveyResponse, SurveyListResponse
from app.services import survey_service

router = APIRouter(prefix="/api/surveys", tags=["surveys"])


@router.post("", response_model=SurveyResponse, status_code=status.HTTP_201_CREATED)
def create_survey(data: SurveyCreate, db: Session = Depends(get_db)):
    return survey_service.create_survey(db, data)


@router.get("", response_model=SurveyListResponse)
def list_surveys(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, max_length=200),
    db: Session = Depends(get_db),
):
    return survey_service.get_surveys(db, page=page, page_size=page_size, search=search)


@router.get("/{survey_id}", response_model=SurveyResponse)
def get_survey(survey_id: int, db: Session = Depends(get_db)):
    return survey_service.get_survey(db, survey_id)


@router.patch("/{survey_id}", response_model=SurveyResponse)
def update_survey(survey_id: int, data: SurveyUpdate, db: Session = Depends(get_db)):
    return survey_service.update_survey(db, survey_id, data)


@router.delete("/{survey_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_survey(survey_id: int, db: Session = Depends(get_db)):
    survey_service.delete_survey(db, survey_id)
