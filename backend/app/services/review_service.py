from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException

from app.models.respondent import Respondent, RespondentGroup
from app.models.review import ReviewAuditEntry, ReviewStatus
from app.models.survey import Survey
from app.schemas.review import ReviewUpdate


def _summary(db: Session, survey: Survey) -> dict:
    latest = db.execute(
        select(ReviewAuditEntry)
        .where(ReviewAuditEntry.survey_id == survey.id)
        .order_by(ReviewAuditEntry.reviewed_at.desc(), ReviewAuditEntry.id.desc())
        .limit(1)
    ).scalar_one_or_none()
    respondent_count = db.scalar(
        select(func.count(Respondent.id)).where(Respondent.survey_id == survey.id)
    ) or 0
    group_count = db.scalar(
        select(func.count(RespondentGroup.id)).where(RespondentGroup.survey_id == survey.id)
    ) or 0
    return {
        "survey_id": survey.id,
        "survey_name": survey.name,
        "survey_status": survey.status,
        "respondent_count": respondent_count,
        "respondent_group_count": group_count,
        "latest_review": latest,
        "review_status": latest.status if latest else ReviewStatus.pending,
        "reviewer_notes": latest.reviewer_notes if latest else None,
        "reviewed_at": latest.reviewed_at if latest else None,
    }


def list_reviews(db: Session, review_status: ReviewStatus | None = None) -> list[dict]:
    surveys = db.execute(select(Survey).order_by(Survey.updated_at.desc(), Survey.id)).scalars().all()
    summaries = [_summary(db, survey) for survey in surveys]
    if review_status is not None:
        summaries = [item for item in summaries if item["review_status"] == review_status]
    return summaries


def get_review(db: Session, survey_id: int) -> dict:
    survey = db.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail=f"Survey {survey_id} not found")
    history = db.execute(
        select(ReviewAuditEntry)
        .where(ReviewAuditEntry.survey_id == survey_id)
        .order_by(ReviewAuditEntry.reviewed_at.desc(), ReviewAuditEntry.id.desc())
    ).scalars().all()
    return {**_summary(db, survey), "review_history": history}


def update_review(db: Session, survey_id: int, data: ReviewUpdate) -> dict:
    survey = db.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail=f"Survey {survey_id} not found")
    latest = db.execute(
        select(ReviewAuditEntry)
        .where(ReviewAuditEntry.survey_id == survey_id)
        .order_by(ReviewAuditEntry.reviewed_at.desc(), ReviewAuditEntry.id.desc())
        .limit(1)
    ).scalar_one_or_none()
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=422, detail="Provide a review status or reviewer notes.")

    entry = ReviewAuditEntry(
        survey_id=survey_id,
        status=updates.get("status", latest.status if latest else ReviewStatus.pending),
        reviewer_notes=updates.get("reviewer_notes", latest.reviewer_notes if latest else None),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return get_review(db, survey_id)
