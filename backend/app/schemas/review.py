from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.review import ReviewStatus
from app.models.survey import SurveyStatus


class ReviewUpdate(BaseModel):
    status: ReviewStatus | None = None
    reviewer_notes: str | None = Field(default=None, max_length=10000)


class ReviewAuditResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: ReviewStatus
    reviewer_notes: str | None
    reviewed_at: datetime


class ReviewSummary(BaseModel):
    survey_id: int
    survey_name: str
    survey_status: SurveyStatus
    respondent_count: int
    respondent_group_count: int
    latest_review: ReviewAuditResponse | None
    review_status: ReviewStatus
    reviewer_notes: str | None
    reviewed_at: datetime | None


class ReviewDetail(ReviewSummary):
    review_history: list[ReviewAuditResponse]
