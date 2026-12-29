from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.questionnaire import (
    Question,
    Questionnaire,
    QuestionApplicableTo,
    QuestionResponseType,
)
from app.models.survey import Survey


DEFAULT_QUESTIONNAIRE_NAME = "Basic respondent survey"
DEFAULT_QUESTIONNAIRE_DESCRIPTION = (
    "Collects the respondent's name, age and self-described gender."
)

DEFAULT_QUESTIONNAIRE_QUESTIONS = [
    {
        "question_key": "respondent_name",
        "question_text": "What's your name?",
        "response_type": QuestionResponseType.text,
        "applicable_to": QuestionApplicableTo.respondent,
        "required": True,
        "validation_rules": {"min_length": 1, "max_length": 100},
        "display_order": 1,
    },
    {
        "question_key": "respondent_age",
        "question_text": "What's your age?",
        "response_type": QuestionResponseType.integer,
        "applicable_to": QuestionApplicableTo.respondent,
        "required": True,
        "validation_rules": {"min": 0, "max": 120},
        "display_order": 2,
    },
    {
        "question_key": "respondent_gender",
        "question_text": "What's your gender?",
        "response_type": QuestionResponseType.text,
        "applicable_to": QuestionApplicableTo.respondent,
        "required": True,
        "validation_rules": {"min_length": 1, "max_length": 100},
        "display_order": 3,
    },
]


def add_default_questionnaire(db: Session, survey: Survey) -> Questionnaire:
    questionnaire = Questionnaire(
        survey_id=survey.id,
        name=DEFAULT_QUESTIONNAIRE_NAME,
        description=DEFAULT_QUESTIONNAIRE_DESCRIPTION,
    )
    db.add(questionnaire)
    db.flush()

    db.add_all(
        [
            Question(questionnaire_id=questionnaire.id, **question_data)
            for question_data in DEFAULT_QUESTIONNAIRE_QUESTIONS
        ]
    )
    return questionnaire


def _get_questionnaire_or_404(db: Session, questionnaire_id: int) -> Questionnaire:
    questionnaire = db.execute(
        select(Questionnaire)
        .where(Questionnaire.id == questionnaire_id)
        .options(selectinload(Questionnaire.questions))
    ).scalar_one_or_none()
    if questionnaire is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Questionnaire {questionnaire_id} not found",
        )
    return questionnaire


def get_survey_questionnaire(db: Session, survey_id: int) -> Questionnaire:
    if db.get(Survey, survey_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Survey {survey_id} not found",
        )

    questionnaire = db.execute(
        select(Questionnaire)
        .where(Questionnaire.survey_id == survey_id)
        .order_by((Questionnaire.name == DEFAULT_QUESTIONNAIRE_NAME).desc(), Questionnaire.id)
        .limit(1)
        .options(selectinload(Questionnaire.questions))
    ).scalar_one_or_none()
    if questionnaire is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Questionnaire for survey {survey_id} not found",
        )
    return questionnaire


def get_questionnaire(db: Session, questionnaire_id: int) -> Questionnaire:
    return _get_questionnaire_or_404(db, questionnaire_id)
