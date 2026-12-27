from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.call import CallStatus, CallType


class CallCreate(BaseModel):
    survey_id: int = Field(gt=0)
    respondent_id: int | None = Field(default=None, gt=0)
    respondent_group_id: int | None = Field(default=None, gt=0)
    call_type: CallType = CallType.survey
    scheduled_at: datetime

    @model_validator(mode="after")
    def validate_target_and_time(self):
        if (self.respondent_id is None) == (self.respondent_group_id is None):
            raise ValueError("Select exactly one respondent or respondent group.")
        if self.scheduled_at.tzinfo is None or self.scheduled_at.utcoffset() is None:
            raise ValueError("scheduled_at must include a timezone.")
        if self.scheduled_at.astimezone(timezone.utc) < datetime.now(timezone.utc):
            raise ValueError("scheduled_at must be in the future.")
        return self


class CallResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    survey_id: int
    respondent_id: int | None
    respondent_group_id: int | None
    call_type: CallType
    scheduled_at: datetime
    status: CallStatus
    provider: str
    provider_call_id: str | None
    started_at: datetime | None
    completed_at: datetime | None
    duration_seconds: int | None
    failure_reason: str | None
    created_at: datetime
