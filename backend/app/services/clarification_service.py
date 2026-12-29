from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.call import CallSession, CallStatus, CallType
from app.models.clarification import Clarification, ClarificationStatus
from app.models.questionnaire import Question
from app.models.reconciliation import ReconciliationResult, ReconciliationStatus
from app.models.respondent import Respondent
from app.models.response import SurveyResponse
from app.schemas.call import CallCreate
from app.services import call_service


def _get(db: Session, clarification_id: int, *, lock: bool = False) -> Clarification:
    query = select(Clarification).where(Clarification.id == clarification_id)
    item = db.execute(query.with_for_update() if lock else query).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="Clarification not found.")
    return item


def for_call(db: Session, call_id: int) -> Clarification | None:
    return db.execute(select(Clarification).where(Clarification.call_session_id == call_id)).scalar_one_or_none()


def _close(item: Clarification, status: ClarificationStatus, note: str | None = None) -> None:
    item.status = status
    item.active_key = None
    item.resolution_note = note
    item.resolved_at = datetime.now(timezone.utc)


def create(db: Session, result_id: int, respondent_id: int) -> Clarification:
    result = db.execute(select(ReconciliationResult).where(
        ReconciliationResult.id == result_id
    ).with_for_update()).scalar_one_or_none()
    if result is None:
        raise HTTPException(status_code=404, detail="Reconciliation result not found.")
    if result.status == ReconciliationStatus.consistent:
        raise HTTPException(status_code=409, detail="This reconciliation result is already consistent.")
    participant = next((v for v in result.compared_values if v["respondent_id"] == respondent_id), None)
    if participant is None:
        raise HTTPException(status_code=422, detail="Select a respondent included in this comparison.")
    respondent = db.get(Respondent, respondent_id)
    if respondent is None or respondent.survey_id != result.survey_id:
        raise HTTPException(status_code=422, detail="The selected respondent no longer belongs to this survey.")
    question = db.get(Question, result.question_id)
    item = Clarification(
        survey_id=result.survey_id, reconciliation_id=result.id, respondent_id=respondent_id,
        question_id=result.question_id, source_response_id=participant.get("response_id"),
        prompt=f"Please clarify your answer to this question: {question.question_text}",
        status=ClarificationStatus.pending, active_key=f"{result.id}:{respondent_id}",
    )
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An active clarification already exists for this respondent and result.") from exc
    db.refresh(item)
    return item


def schedule(db: Session, clarification_id: int, scheduled_at: datetime) -> Clarification:
    item = _get(db, clarification_id, lock=True)
    if item.status != ClarificationStatus.pending:
        raise HTTPException(status_code=409, detail="Only pending clarifications can be scheduled.")
    result = db.get(ReconciliationResult, item.reconciliation_id)
    if result is None or result.status == ReconciliationStatus.consistent:
        raise HTTPException(status_code=409, detail="This reconciliation result no longer needs clarification.")
    call = call_service.create_call(db, CallCreate(
        survey_id=item.survey_id, respondent_id=item.respondent_id,
        call_type=CallType.follow_up, scheduled_at=scheduled_at,
    ), commit=False)
    item.call_session_id = call.id
    item.status = ClarificationStatus.scheduled
    db.commit()
    db.refresh(item)
    return item


def cancel_for_call(db: Session, call_id: int, note: str = "Follow-up session cancelled.") -> None:
    item = for_call(db, call_id)
    if item and item.status == ClarificationStatus.scheduled:
        _close(item, ClarificationStatus.cancelled, note)


def cancel(db: Session, clarification_id: int) -> Clarification:
    item = _get(db, clarification_id, lock=True)
    if item.status in {ClarificationStatus.resolved, ClarificationStatus.cancelled}:
        raise HTTPException(status_code=409, detail="This clarification is already closed.")
    if item.call_session_id:
        call = db.get(CallSession, item.call_session_id)
        if call and call.status in {CallStatus.accepted, CallStatus.in_progress}:
            raise HTTPException(status_code=409, detail="The follow-up session is already active.")
        if call and call.status in {CallStatus.scheduled, CallStatus.available}:
            call.status = CallStatus.cancelled
            call.completed_at = datetime.now(timezone.utc)
    _close(item, ClarificationStatus.cancelled, "Cancelled by reviewer.")
    db.commit()
    db.refresh(item)
    return item


def resolve(db: Session, clarification_id: int, note: str) -> Clarification:
    item = _get(db, clarification_id, lock=True)
    if item.status not in {ClarificationStatus.pending, ClarificationStatus.completed}:
        raise HTTPException(status_code=409, detail="Only pending or completed clarifications can be resolved.")
    _close(item, ClarificationStatus.resolved, note)
    db.commit()
    db.refresh(item)
    return item


def link_answer(db: Session, call_id: int | None, response: SurveyResponse, *, confirmed: bool) -> None:
    if call_id is None:
        return
    item = for_call(db, call_id)
    if item is None or item.status != ClarificationStatus.scheduled:
        return
    if response.question_id != item.question_id or response.respondent_id != item.respondent_id:
        return
    db.flush()
    item.answer_response_id = response.id
    if confirmed:
        item.status = ClarificationStatus.completed
        result = db.get(ReconciliationResult, item.reconciliation_id)
        if result and result.status == ReconciliationStatus.consistent:
            _close(item, ClarificationStatus.resolved, "The confirmed follow-up made the comparison consistent.")


def finish_for_call(db: Session, call_id: int) -> None:
    item = for_call(db, call_id)
    if item and item.status == ClarificationStatus.scheduled:
        if item.answer_response_id is not None:
            item.status = ClarificationStatus.completed
        else:
            _close(item, ClarificationStatus.cancelled, "Follow-up ended without an answer.")


def resolve_consistent(db: Session, result: ReconciliationResult) -> None:
    if result.status != ReconciliationStatus.consistent:
        return
    items = db.scalars(select(Clarification).where(
        Clarification.reconciliation_id == result.id,
        Clarification.status == ClarificationStatus.completed,
        Clarification.answer_response_id.is_not(None),
    )).all()
    for item in items:
        _close(item, ClarificationStatus.resolved, "The comparison is now consistent.")


def get(db: Session, clarification_id: int) -> Clarification:
    return _get(db, clarification_id)


def list_items(db: Session, survey_id: int, status: ClarificationStatus | None,
               reconciliation_id: int | None, respondent_id: int | None, page: int, page_size: int) -> dict:
    from app.models.survey import Survey
    if db.get(Survey, survey_id) is None:
        raise HTTPException(status_code=404, detail="Survey not found.")
    query = select(Clarification).where(Clarification.survey_id == survey_id)
    if status is not None:
        query = query.where(Clarification.status == status)
    if reconciliation_id is not None:
        query = query.where(Clarification.reconciliation_id == reconciliation_id)
    if respondent_id is not None:
        query = query.where(Clarification.respondent_id == respondent_id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(query.order_by(Clarification.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": items, "total": total, "page": page, "page_size": page_size, "pages": (total + page_size - 1) // page_size}


def output(db: Session, item: Clarification) -> dict:
    call = db.get(CallSession, item.call_session_id) if item.call_session_id else None
    return {**{key: getattr(item, key) for key in (
        "id", "survey_id", "reconciliation_id", "respondent_id", "question_id", "source_response_id",
        "answer_response_id", "call_session_id", "prompt", "status", "resolution_note",
        "created_at", "updated_at", "resolved_at",
    )}, "scheduled_at": call.scheduled_at if call else None, "invite_token": call.invite_token if call else None}
