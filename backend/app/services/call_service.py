from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.call import CallSession, CallStatus
from app.models.respondent import Respondent, RespondentGroup, RespondentGroupMember, RespondentStatus
from app.models.survey import Survey
from app.schemas.call import CallCreate


def _get_call_or_404(db: Session, call_id: int) -> CallSession:
    call = db.get(CallSession, call_id)
    if call is None:
        raise HTTPException(status_code=404, detail=f"Session {call_id} not found")
    return call


def get_by_invite_token(db: Session, token: str, *, lock: bool = False) -> CallSession:
    query = select(CallSession).where(CallSession.invite_token == token)
    if lock:
        query = query.with_for_update()
    call = db.execute(query).scalar_one_or_none()
    if call is None:
        raise HTTPException(status_code=404, detail="Browser session invitation not found.")
    return call


def require_active_target(db: Session, respondent_id: int | None, group_id: int | None) -> None:
    if respondent_id is not None:
        person = db.get(Respondent, respondent_id)
        if person is None or person.status != RespondentStatus.active:
            raise HTTPException(status_code=409, detail="Only active respondents can participate.")
    elif group_id is not None:
        statuses = list(db.scalars(select(Respondent.status).join(
            RespondentGroupMember, RespondentGroupMember.respondent_id == Respondent.id
        ).where(RespondentGroupMember.group_id == group_id)))
        if not statuses or any(value != RespondentStatus.active for value in statuses):
            raise HTTPException(status_code=409, detail="The group must contain only active respondents.")


def create_call(db: Session, data: CallCreate, *, commit: bool = True) -> CallSession:
    survey = db.get(Survey, data.survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail=f"Survey {data.survey_id} not found")

    if data.respondent_id is not None:
        respondent = db.get(Respondent, data.respondent_id)
        if respondent is None or respondent.survey_id != data.survey_id:
            raise HTTPException(
                status_code=422,
                detail="The selected respondent must belong to the selected survey.",
            )

    if data.respondent_group_id is not None:
        group = db.get(RespondentGroup, data.respondent_group_id)
        if group is None or group.survey_id != data.survey_id:
            raise HTTPException(
                status_code=422,
                detail="The selected group must belong to the selected survey.",
            )

    require_active_target(db, data.respondent_id, data.respondent_group_id)
    call = CallSession(**data.model_dump(), status=CallStatus.scheduled)
    db.add(call)
    if commit:
        db.commit()
        db.refresh(call)
    else:
        db.flush()
    return call


def list_calls(
    db: Session,
    survey_id: int | None = None,
    respondent_id: int | None = None,
    respondent_group_id: int | None = None,
) -> list[CallSession]:
    query = select(CallSession)
    if survey_id is not None:
        query = query.where(CallSession.survey_id == survey_id)
    if respondent_id is not None:
        query = query.where(CallSession.respondent_id == respondent_id)
    if respondent_group_id is not None:
        query = query.where(CallSession.respondent_group_id == respondent_group_id)
    return db.execute(query.order_by(CallSession.scheduled_at.desc())).scalars().all()


def get_call(db: Session, call_id: int) -> CallSession:
    return _get_call_or_404(db, call_id)


def cancel_call(db: Session, call_id: int) -> CallSession:
    call = db.scalar(select(CallSession).where(CallSession.id == call_id).with_for_update())
    if call is None:
        raise HTTPException(status_code=404, detail="Browser session not found.")
    if call.status not in {CallStatus.scheduled, CallStatus.available}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only a scheduled or available browser session can be cancelled.",
        )
    call.status = CallStatus.cancelled
    call.completed_at = datetime.now(timezone.utc)
    from app.services.clarification_service import cancel_for_call
    cancel_for_call(db, call.id)
    db.commit()
    db.refresh(call)
    return call


def process_due_browser_sessions(session_factory) -> int:
    """Publish due sessions once so invitation pages can notify respondents."""
    db = session_factory()
    try:
        due = db.execute(
            select(CallSession)
            .where(
                CallSession.status == CallStatus.scheduled,
                CallSession.scheduled_at <= datetime.now(timezone.utc),
            )
            .order_by(CallSession.scheduled_at, CallSession.id)
            .limit(100)
            .with_for_update(skip_locked=True)
        ).scalars().all()
        for call in due:
            call.status = CallStatus.available
        count = len(due)
        db.commit()
        return count
    finally:
        db.close()
