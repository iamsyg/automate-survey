from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.call import CallSession, CallStatus
from app.models.respondent import Respondent, RespondentGroup, RespondentGroupMember
from app.models.survey import Survey
from app.schemas.call import CallCreate
from app.integrations.twilio_client import TwilioUncertainError
from app.services.call_provider import get_call_provider, is_twilio_configured


def _get_call_or_404(db: Session, call_id: int) -> CallSession:
    call = db.get(CallSession, call_id)
    if call is None:
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")
    return call


def create_call(db: Session, data: CallCreate) -> CallSession:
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

    provider_name = "twilio" if is_twilio_configured() else "mock"
    call = CallSession(
        **data.model_dump(), status=CallStatus.scheduled, provider=provider_name
    )
    db.add(call)
    db.commit()
    db.refresh(call)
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
    call = _get_call_or_404(db, call_id)
    if call.status != CallStatus.scheduled:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only scheduled calls can be cancelled.",
        )
    call.status = CallStatus.cancelled
    db.commit()
    db.refresh(call)
    return call


def process_due_calls(session_factory) -> int:
    """Atomically claim due rows, then dispatch each claimed call once."""
    claimed: list[CallSession] = []
    db = session_factory()
    try:
        due_calls = db.execute(
            select(CallSession)
            .where(
                CallSession.status == CallStatus.scheduled,
                CallSession.scheduled_at <= datetime.now(timezone.utc),
            )
            .order_by(CallSession.scheduled_at, CallSession.id)
            .limit(50)
            .with_for_update(skip_locked=True)
        ).scalars().all()
        for call in due_calls:
            call.status = CallStatus.initiated
            claimed.append(call)
        claimed_ids = [call.id for call in claimed]
        db.commit()
    finally:
        db.close()

    provider = get_call_provider()
    for call_id in claimed_ids:
        db = session_factory()
        try:
            call = db.get(CallSession, call_id)
            if call is None or call.status != CallStatus.initiated:
                continue
            try:
                # Resolve phone number for Twilio calls
                to_number: str | None = None
                if call.respondent_id is not None:
                    db2 = session_factory()
                    try:
                        respondent = db2.get(Respondent, call.respondent_id)
                        to_number = respondent.phone_number if respondent else None
                    finally:
                        db2.close()
                elif call.respondent_group_id is not None and call.provider == "twilio":
                    primary = db.execute(
                        select(Respondent)
                        .join(RespondentGroupMember, RespondentGroupMember.respondent_id == Respondent.id)
                        .where(
                            RespondentGroupMember.group_id == call.respondent_group_id,
                            RespondentGroupMember.is_primary.is_(True),
                        )
                    ).scalar_one_or_none()
                    if primary is None:
                        raise ValueError("Twilio group calls require a primary respondent contact.")
                    to_number = primary.phone_number
                provider_call_id = provider.initiate(call.id, to_number)
                # The provider call can report status before the create request
                # returns. Refresh before writing so a callback's final status
                # is not overwritten by this scheduler.
                db.refresh(call)
                call.provider_call_id = provider_call_id
                # The mock provider represents a successful call without placing a real call.
                # Twilio calls stay in_progress until the status webhook updates them.
                if call.provider == "mock":
                    call.status = CallStatus.completed
                    call.started_at = datetime.now(timezone.utc)
                    call.completed_at = datetime.now(timezone.utc)
                elif call.status == CallStatus.initiated:
                    call.status = CallStatus.ringing
            except Exception as exc:
                if isinstance(exc, TwilioUncertainError):
                    call.status = CallStatus.initiated
                    call.failure_reason = str(exc)[:2000]
                    db.commit()
                    continue
                call.status = CallStatus.failed
                call.failure_reason = str(exc)[:2000]
                call.completed_at = datetime.now(timezone.utc)
            db.commit()
        finally:
            db.close()
    return len(claimed_ids)
