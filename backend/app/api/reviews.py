from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.review import ReviewStatus
from app.schemas.review import ReviewAuditOut, ReviewDetail, ReviewSummaryList, ReviewUpdate
from app.services import review_service

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.get("", response_model=ReviewSummaryList)
def list_reviews(
    status: ReviewStatus | None = None,
    search: str | None = Query(default=None, max_length=255),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return review_service.list_reviews(db, status, search, page, page_size)


@router.get("/{survey_id}", response_model=ReviewDetail)
def get_review(
    survey_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    audit_page: int = Query(default=1, ge=1),
    audit_page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return review_service.get_review(db, survey_id, page, page_size, audit_page, audit_page_size)


@router.patch("/{survey_id}", response_model=ReviewAuditOut)
def update_review(survey_id: int, data: ReviewUpdate, db: Session = Depends(get_db)):
    return review_service.update_review(db, survey_id, data)
