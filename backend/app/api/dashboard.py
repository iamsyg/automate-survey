from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.call import CallSession, CallStatus
from app.models.respondent import Respondent
from app.models.response import SurveyResponse
from app.models.survey import Survey, SurveyStatus
from app.models.survey_document import SurveyDocument

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _count(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0


def _status_counts(db: Session, model) -> list[dict]:
    rows = db.execute(select(model.status, func.count()).group_by(model.status))
    return [{"status": getattr(status, "value", status), "count": count} for status, count in rows]


def _daily_counts(db: Session, column, start: datetime, end: datetime, *conditions) -> dict:
    day = cast(func.timezone("UTC", column), Date)
    rows = db.execute(select(day, func.count()).where(column >= start, column < end, *conditions).group_by(day))
    return dict(rows.tuples().all())


@router.get("/metrics")
def dashboard_metrics(days: int = Query(30, ge=7, le=90), db: Session = Depends(get_db)):
    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=days - 1)
    start = datetime.combine(first_day, time.min, tzinfo=timezone.utc)
    end = datetime.combine(today + timedelta(days=1), time.min, tzinfo=timezone.utc)
    calls = _daily_counts(db, CallSession.created_at, start, end)
    completed = _daily_counts(db, CallSession.completed_at, start, end, CallSession.status == CallStatus.completed)
    responses = _daily_counts(db, SurveyResponse.created_at, start, end)
    trend = []
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        trend.append({"date": day.isoformat(), "sessions": calls.get(day, 0),
                      "completed": completed.get(day, 0), "responses": responses.get(day, 0)})

    respondent_count = select(func.count()).select_from(Respondent).where(
        Respondent.survey_id == Survey.id).correlate(Survey).scalar_subquery()
    session_count = select(func.count()).select_from(CallSession).where(
        CallSession.survey_id == Survey.id).correlate(Survey).scalar_subquery()
    recent = db.execute(select(Survey.id, Survey.name, Survey.status, Survey.created_at,
                               respondent_count, session_count)
                        .order_by(Survey.created_at.desc(), Survey.id.desc()).limit(5))
    total_sessions = _count(db, CallSession)
    completed_sessions = _count(db, CallSession, CallSession.status == CallStatus.completed)
    return {
        "days": days,
        "timezone": "UTC",
        "generated_at": datetime.now(timezone.utc),
        "summary": {
            "surveys": _count(db, Survey),
            "active_surveys": _count(db, Survey, Survey.status == SurveyStatus.active),
            "respondents": _count(db, Respondent),
            "sessions": total_sessions,
            "completed_sessions": completed_sessions,
            "responses": _count(db, SurveyResponse),
            "documents": _count(db, SurveyDocument),
            "documents_to_review": _count(db, SurveyDocument, SurveyDocument.status == "review"),
        },
        "completion_rate": round(100 * completed_sessions / total_sessions, 1) if total_sessions else 0,
        "survey_statuses": _status_counts(db, Survey),
        "session_statuses": _status_counts(db, CallSession),
        "trend": trend,
        "recent_surveys": [
            {"id": row[0], "name": row[1], "status": row[2].value, "created_at": row[3],
             "respondents": row[4], "sessions": row[5]} for row in recent
        ],
    }
