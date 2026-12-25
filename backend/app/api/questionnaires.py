from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.questionnaire import QuestionnaireResponse
from app.services import questionnaire_service


router = APIRouter(tags=["questionnaires"])


@router.get(
    "/api/surveys/{survey_id}/questionnaire",
    response_model=QuestionnaireResponse,
)
def get_survey_questionnaire(survey_id: int, db: Session = Depends(get_db)):
    return questionnaire_service.get_survey_questionnaire(db, survey_id)


@router.get(
    "/api/questionnaires/{questionnaire_id}",
    response_model=QuestionnaireResponse,
)
def get_questionnaire(questionnaire_id: int, db: Session = Depends(get_db)):
    return questionnaire_service.get_questionnaire(db, questionnaire_id)
