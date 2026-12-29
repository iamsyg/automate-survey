from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.reconciliation import ReconciliationStatus
from app.schemas.reconciliation import (
    ReconciliationListOut, ReconciliationOut, ReconciliationRuleCreate, ReconciliationRuleOut,
)
from app.services import reconciliation_service

router = APIRouter(tags=["reconciliation"])


@router.get("/api/surveys/{survey_id}/reconciliation", response_model=ReconciliationListOut)
def list_reconciliation(
    survey_id: int,
    status: ReconciliationStatus | None = Query(default=None),
    respondent_group_id: int | None = Query(default=None, gt=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return reconciliation_service.list_results(db, survey_id, status, respondent_group_id, page, page_size)


@router.get("/api/reconciliation/{result_id}", response_model=ReconciliationOut)
def get_reconciliation(result_id: int, db: Session = Depends(get_db)):
    return reconciliation_service.get_result(db, result_id)


@router.post("/api/surveys/{survey_id}/reconciliation/recalculate")
def recalculate_reconciliation(survey_id: int, db: Session = Depends(get_db)):
    count = reconciliation_service.recalculate(db, survey_id)
    db.commit()
    return {"recalculated": count}


@router.get("/api/surveys/{survey_id}/reconciliation/rules", response_model=list[ReconciliationRuleOut])
def list_rules(survey_id: int, db: Session = Depends(get_db)):
    return reconciliation_service.list_rules(db, survey_id)


@router.post("/api/surveys/{survey_id}/reconciliation/rules", response_model=ReconciliationRuleOut, status_code=status.HTTP_201_CREATED)
def create_rule(survey_id: int, data: ReconciliationRuleCreate, db: Session = Depends(get_db)):
    return reconciliation_service.create_rule(db, survey_id, data)


@router.delete("/api/surveys/{survey_id}/reconciliation/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(survey_id: int, rule_id: int, db: Session = Depends(get_db)):
    reconciliation_service.delete_rule(db, survey_id, rule_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
