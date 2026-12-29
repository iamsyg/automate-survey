from collections import Counter, defaultdict

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.call import CallSession, CallStatus
from app.models.clarification import Clarification, ClarificationStatus
from app.models.reconciliation import ReconciliationResult, ReconciliationStatus
from app.models.respondent import Respondent
from app.models.response import SurveyResponse
from app.models.review import ReviewAudit, ReviewStatus
from app.models.survey import Survey
from app.models.voice_session import ConversationMessage, VoiceSession
from app.schemas.review import ReviewUpdate
from app.services import clarification_service, reconciliation_service, response_service


def _latest(db: Session, survey_ids: list[int]) -> dict[tuple[int, int | None], ReviewAudit]:
    if not survey_ids:
        return {}
    latest = select(func.max(ReviewAudit.id).label("id")).where(
        ReviewAudit.survey_id.in_(survey_ids)
    ).group_by(ReviewAudit.survey_id, ReviewAudit.call_session_id).subquery()
    rows = db.scalars(select(ReviewAudit).join(latest, ReviewAudit.id == latest.c.id)).all()
    return {(row.survey_id, row.call_session_id): row for row in rows}


def _decision(audit: ReviewAudit | None) -> dict:
    return {
        "status": audit.status if audit else ReviewStatus.pending,
        "note": audit.note if audit else None,
        "reviewer": audit.reviewer if audit else None,
        "decided_at": audit.created_at if audit else None,
        "reviewed_at": audit.created_at if audit and audit.status == ReviewStatus.reviewed else None,
    }


def _counts(db: Session, model, survey_ids: list[int], *conditions) -> dict[int, int]:
    rows = db.execute(select(model.survey_id, func.count()).where(
        model.survey_id.in_(survey_ids), *conditions
    ).group_by(model.survey_id)).all()
    return dict(rows)


def _summaries(db: Session, surveys: list[Survey]) -> list[dict]:
    ids = [survey.id for survey in surveys]
    if not ids:
        return []
    latest = _latest(db, ids)
    respondents = _counts(db, Respondent, ids)
    calls = _counts(db, CallSession, ids)
    completed = _counts(db, CallSession, ids, CallSession.status == CallStatus.completed)
    responses = _counts(db, SurveyResponse, ids)
    discrepancies = _counts(db, ReconciliationResult, ids, ReconciliationResult.status != ReconciliationStatus.consistent)
    clarifications = _counts(db, Clarification, ids, Clarification.status.in_([
        ClarificationStatus.pending, ClarificationStatus.scheduled, ClarificationStatus.completed,
    ]))
    record_statuses = defaultdict(Counter)
    for (survey_id, call_id), audit in latest.items():
        if call_id is not None:
            record_statuses[survey_id][audit.status] += 1
    return [{
        "survey_id": survey.id, "survey_name": survey.name, "survey_status": survey.status,
        **_decision(latest.get((survey.id, None))),
        "respondent_count": respondents.get(survey.id, 0),
        "record_count": calls.get(survey.id, 0), "completed_records": completed.get(survey.id, 0),
        "response_count": responses.get(survey.id, 0),
        "reviewed_records": record_statuses[survey.id][ReviewStatus.reviewed],
        "verification_records": record_statuses[survey.id][ReviewStatus.needs_verification],
        "pending_records": calls.get(survey.id, 0) - record_statuses[survey.id][ReviewStatus.reviewed]
                           - record_statuses[survey.id][ReviewStatus.needs_verification],
        "discrepancy_count": discrepancies.get(survey.id, 0),
        "unresolved_clarifications": clarifications.get(survey.id, 0),
    } for survey in surveys]


def _page(items: list, total: int, page: int, page_size: int) -> dict:
    return {"items": items, "total": total, "page": page, "page_size": page_size,
            "pages": (total + page_size - 1) // page_size}


def list_reviews(db: Session, status: ReviewStatus | None, search: str | None, page: int, page_size: int) -> dict:
    query = select(Survey)
    if search:
        query = query.where(Survey.name.ilike(f"%{search}%"))
    if status is not None:
        latest_status = select(ReviewAudit.status).where(
            ReviewAudit.survey_id == Survey.id, ReviewAudit.call_session_id.is_(None)
        ).order_by(ReviewAudit.id.desc()).limit(1).correlate(Survey).scalar_subquery()
        condition = latest_status == status
        if status == ReviewStatus.pending:
            condition = condition | latest_status.is_(None)
        query = query.where(condition)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    surveys = list(db.scalars(query.order_by(Survey.id.desc()).offset((page - 1) * page_size).limit(page_size)))
    return _page(_summaries(db, surveys), total, page, page_size)


def _survey(db: Session, survey_id: int, *, lock: bool = False) -> Survey:
    query = select(Survey).where(Survey.id == survey_id)
    survey = db.scalar(query.with_for_update() if lock else query)
    if survey is None:
        raise HTTPException(status_code=404, detail="Survey not found.")
    return survey


def _records(db: Session, survey_id: int, page: int, page_size: int, latest: dict) -> dict:
    query = select(CallSession).where(CallSession.survey_id == survey_id).options(
        joinedload(CallSession.respondent), joinedload(CallSession.respondent_group)
    )
    total = db.scalar(select(func.count()).select_from(CallSession).where(CallSession.survey_id == survey_id)) or 0
    calls = list(db.scalars(query.order_by(CallSession.id.desc()).offset((page - 1) * page_size).limit(page_size)))
    ids = [call.id for call in calls]
    responses = defaultdict(list)
    transcripts = defaultdict(list)
    if ids:
        for response in db.scalars(response_service._response_query().where(
            SurveyResponse.call_session_id.in_(ids)
        ).order_by(SurveyResponse.id)).unique():
            responses[response.call_session_id].append(response_service._out(response, include_corrections=True))
        messages = db.execute(select(VoiceSession.call_session_id, ConversationMessage).join(
            ConversationMessage, ConversationMessage.session_id == VoiceSession.id
        ).where(VoiceSession.call_session_id.in_(ids)).order_by(ConversationMessage.id)).all()
        for call_id, message in messages:
            transcripts[call_id].append(message)
    items = [{
        "call_session_id": call.id, "respondent_id": call.respondent_id,
        "respondent_name": call.respondent.full_name if call.respondent else
                           call.respondent_group.group_name if call.respondent_group else "Unknown respondent",
        "call_type": call.call_type, "call_status": call.status, "scheduled_at": call.scheduled_at,
        **_decision(latest.get((survey_id, call.id))),
        "responses": responses[call.id], "transcript": transcripts[call.id],
    } for call in calls]
    return _page(items, total, page, page_size)


def get_review(db: Session, survey_id: int, page: int, page_size: int, audit_page: int, audit_page_size: int) -> dict:
    survey = _survey(db, survey_id)
    latest = _latest(db, [survey_id])
    discrepancies = db.scalars(select(ReconciliationResult).where(
        ReconciliationResult.survey_id == survey_id,
        ReconciliationResult.status != ReconciliationStatus.consistent,
    ).order_by(ReconciliationResult.id)).all()
    people = {person.id: person.full_name for person in db.scalars(
        select(Respondent).where(Respondent.survey_id == survey_id)
    )}
    clarifications = db.scalars(select(Clarification).where(
        Clarification.survey_id == survey_id
    ).order_by(Clarification.id.desc())).all()
    audit_query = select(ReviewAudit).where(ReviewAudit.survey_id == survey_id)
    audit_total = db.scalar(select(func.count()).select_from(audit_query.subquery())) or 0
    audits = list(db.scalars(audit_query.order_by(ReviewAudit.id.desc()).offset(
        (audit_page - 1) * audit_page_size
    ).limit(audit_page_size)))
    return {
        "summary": _summaries(db, [survey])[0],
        "records": _records(db, survey_id, page, page_size, latest),
        "discrepancies": [reconciliation_service._out(item) for item in discrepancies],
        "clarifications": [{
            **{key: getattr(item, key) for key in (
                "id", "respondent_id", "reconciliation_id", "source_response_id", "answer_response_id",
                "call_session_id", "prompt", "status", "resolution_note", "created_at",
            )}, "respondent_name": people.get(item.respondent_id, f"Respondent #{item.respondent_id}"),
        } for item in clarifications],
        "audit": _page(audits, audit_total, audit_page, audit_page_size),
    }


def update_review(db: Session, survey_id: int, data: ReviewUpdate) -> ReviewAudit:
    # Serialize decisions for a survey so the recorded previous status stays accurate.
    _survey(db, survey_id, lock=True)
    if data.call_session_id is not None:
        call = db.scalar(select(CallSession).where(
            CallSession.id == data.call_session_id, CallSession.survey_id == survey_id
        ))
        if call is None:
            raise HTTPException(status_code=404, detail="Record not found in this survey.")
    previous = _latest(db, [survey_id]).get((survey_id, data.call_session_id))
    audit = ReviewAudit(survey_id=survey_id, call_session_id=data.call_session_id,
                        previous_status=previous.status if previous else ReviewStatus.pending,
                        status=data.status, note=data.note, reviewer=data.reviewer)
    db.add(audit)
    db.commit()
    db.refresh(audit)
    return audit
