from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.review import ReviewStatus
from app.schemas.review import ReviewDetail, ReviewSummary, ReviewUpdate
from app.services import review_service

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.get("", response_model=list[ReviewSummary])
def list_reviews(
    review_status: ReviewStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    return review_service.list_reviews(db, review_status)


@router.get("/{survey_id}", response_model=ReviewDetail)
def get_review(survey_id: int, db: Session = Depends(get_db)):
    return review_service.get_review(db, survey_id)


@router.patch("/{survey_id}", response_model=ReviewDetail)
def update_review(survey_id: int, data: ReviewUpdate, db: Session = Depends(get_db)):
    return review_service.update_review(db, survey_id, data)
