from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.clarification import ClarificationStatus


class ClarificationCreate(BaseModel):
    respondent_id: int = Field(gt=0)


class ClarificationSchedule(BaseModel):
    scheduled_at: datetime

    @field_validator("scheduled_at")
    @classmethod
    def future_time(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None or value <= datetime.now(timezone.utc):
            raise ValueError("scheduled_at must be a future time with a timezone")
        return value


class ClarificationResolve(BaseModel):
    note: str = Field(min_length=1, max_length=2000)

    @field_validator("note")
    @classmethod
    def nonblank_note(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("A resolution note is required.")
        return value.strip()


class ClarificationOut(BaseModel):
    id: int
    survey_id: int
    reconciliation_id: int
    respondent_id: int
    question_id: int
    source_response_id: int | None
    answer_response_id: int | None
    call_session_id: int | None
    prompt: str
    status: ClarificationStatus
    resolution_note: str | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    scheduled_at: datetime | None = None
    invite_token: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ClarificationListOut(BaseModel):
    items: list[ClarificationOut]
    total: int
    page: int
    page_size: int
    pages: int
