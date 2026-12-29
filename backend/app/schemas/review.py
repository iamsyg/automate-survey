from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.review import ReviewStatus
from app.schemas.clarification import ClarificationOut
from app.schemas.reconciliation import ReconciliationOut
from app.schemas.response import SurveyResponseOut
from app.schemas.survey import SurveyStatus


class ReviewUpdate(BaseModel):
    status: ReviewStatus
    note: str | None = Field(default=None, max_length=2000)
    reviewer: str | None = Field(default=None, max_length=255)
    call_session_id: int | None = Field(default=None, gt=0)

    @field_validator("note", "reviewer")
    @classmethod
    def trim_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class ReviewAuditOut(BaseModel):
    id: int
    survey_id: int
    call_session_id: int | None
    previous_status: ReviewStatus
    status: ReviewStatus
    note: str | None
    reviewer: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReviewSummary(BaseModel):
    survey_id: int
    survey_name: str
    survey_status: SurveyStatus
    status: ReviewStatus
    note: str | None
    reviewer: str | None
    decided_at: datetime | None
    reviewed_at: datetime | None
    respondent_count: int
    record_count: int
    completed_records: int
    response_count: int
    pending_records: int
    reviewed_records: int
    verification_records: int
    discrepancy_count: int
    unresolved_clarifications: int


class ReviewSummaryList(BaseModel):
    items: list[ReviewSummary]
    total: int
    page: int
    page_size: int
    pages: int


class ReviewMessage(BaseModel):
    id: int
    role: str
    content: str
    english_text: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReviewRecord(BaseModel):
    call_session_id: int
    respondent_id: int | None
    respondent_name: str
    call_type: str
    call_status: str
    scheduled_at: datetime
    status: ReviewStatus
    note: str | None
    reviewer: str | None
    decided_at: datetime | None
    reviewed_at: datetime | None
    responses: list[SurveyResponseOut]
    transcript: list[ReviewMessage]


class ReviewClarification(BaseModel):
    id: int
    respondent_id: int
    respondent_name: str
    reconciliation_id: int
    source_response_id: int | None
    answer_response_id: int | None
    call_session_id: int | None
    prompt: str
    status: str
    resolution_note: str | None
    created_at: datetime


class ReviewRecordPage(BaseModel):
    items: list[ReviewRecord]
    total: int
    page: int
    page_size: int
    pages: int


class ReviewAuditPage(BaseModel):
    items: list[ReviewAuditOut]
    total: int
    page: int
    page_size: int
    pages: int


class ReviewDetail(BaseModel):
    summary: ReviewSummary
    records: ReviewRecordPage
    discrepancies: list[ReconciliationOut]
    clarifications: list[ReviewClarification]
    audit: ReviewAuditPage
