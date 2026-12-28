from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.questionnaire import QuestionResponseType
from app.models.response import ResponseStatus


class ResponseValue(BaseModel):
    value: str | int | bool | None


class ResponseCorrectionCreate(BaseModel):
    corrected_value: ResponseValue
    note: str | None = Field(default=None, max_length=2000)


class ResponseCorrectionOut(BaseModel):
    id: int
    previous_value: dict[str, Any] | None
    corrected_value: dict[str, Any]
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SurveyResponseOut(BaseModel):
    id: int
    survey_id: int
    respondent_id: int | None
    respondent_name: str | None
    respondent_group_id: int | None
    call_session_id: int
    question_id: int
    question_key: str
    question_text: str
    response_type: QuestionResponseType
    raw_transcript: str
    extracted_value: dict[str, Any]
    confirmed_value: dict[str, Any] | None
    confidence_score: float | None
    source: str
    status: ResponseStatus
    created_at: datetime
    updated_at: datetime
    corrections: list[ResponseCorrectionOut] = []


class SurveyResponseListOut(BaseModel):
    items: list[SurveyResponseOut]
    total: int
    page: int
    page_size: int
    pages: int
