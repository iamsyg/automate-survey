from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.clarification import ClarificationStatus
from app.schemas.clarification import (
    ClarificationCreate, ClarificationListOut, ClarificationOut, ClarificationResolve, ClarificationSchedule,
)
from app.services import clarification_service as service

router = APIRouter(tags=["clarifications"])


@router.post("/api/reconciliation/{result_id}/clarifications", response_model=ClarificationOut, status_code=status.HTTP_201_CREATED)
def create(result_id: int, data: ClarificationCreate, db: Session = Depends(get_db)):
    return service.output(db, service.create(db, result_id, data.respondent_id))


@router.get("/api/surveys/{survey_id}/clarifications", response_model=ClarificationListOut)
def list_items(
    survey_id: int,
    status: ClarificationStatus | None = Query(default=None),
    reconciliation_id: int | None = Query(default=None, gt=0),
    respondent_id: int | None = Query(default=None, gt=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    result = service.list_items(db, survey_id, status, reconciliation_id, respondent_id, page, page_size)
    result["items"] = [service.output(db, item) for item in result["items"]]
    return result


@router.get("/api/clarifications/{clarification_id}", response_model=ClarificationOut)
def get(clarification_id: int, db: Session = Depends(get_db)):
    return service.output(db, service.get(db, clarification_id))


@router.post("/api/clarifications/{clarification_id}/schedule", response_model=ClarificationOut)
def schedule(clarification_id: int, data: ClarificationSchedule, db: Session = Depends(get_db)):
    return service.output(db, service.schedule(db, clarification_id, data.scheduled_at))


@router.post("/api/clarifications/{clarification_id}/cancel", response_model=ClarificationOut)
def cancel(clarification_id: int, db: Session = Depends(get_db)):
    return service.output(db, service.cancel(db, clarification_id))


@router.post("/api/clarifications/{clarification_id}/resolve", response_model=ClarificationOut)
def resolve(clarification_id: int, data: ClarificationResolve, db: Session = Depends(get_db)):
    return service.output(db, service.resolve(db, clarification_id, data.note))
