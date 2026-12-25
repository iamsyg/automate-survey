import math
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func, or_
from fastapi import HTTPException, status

from app.models.survey import Survey
from app.schemas.survey import SurveyCreate, SurveyUpdate
from app.services.questionnaire_service import add_default_questionnaire


def create_survey(db: Session, data: SurveyCreate) -> Survey:
    survey = Survey(**data.model_dump())
    db.add(survey)
    db.flush()
    add_default_questionnaire(db, survey)
    db.commit()
    db.refresh(survey)
    return survey


def get_surveys(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
) -> dict:
    query = select(Survey)
    count_query = select(func.count()).select_from(Survey)

    if search:
        pattern = f"%{search}%"
        filter_clause = or_(
            Survey.name.ilike(pattern),
            Survey.description.ilike(pattern),
        )
        query = query.where(filter_clause)
        count_query = count_query.where(filter_clause)

    total = db.execute(count_query).scalar_one()
    offset = (page - 1) * page_size
    surveys = db.execute(
        query.order_by(Survey.created_at.desc()).offset(offset).limit(page_size)
    ).scalars().all()

    return {
        "items": surveys,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, math.ceil(total / page_size)),
    }


def get_survey(db: Session, survey_id: int) -> Survey:
    survey = db.get(Survey, survey_id)
    if not survey:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Survey {survey_id} not found",
        )
    return survey


def update_survey(db: Session, survey_id: int, data: SurveyUpdate) -> Survey:
    survey = get_survey(db, survey_id)
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(survey, field, value)
    db.commit()
    db.refresh(survey)
    return survey


def delete_survey(db: Session, survey_id: int) -> None:
    survey = get_survey(db, survey_id)
    db.delete(survey)
    db.commit()
