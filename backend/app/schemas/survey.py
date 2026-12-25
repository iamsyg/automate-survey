from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.survey import SurveyType, SurveyStatus


class SurveyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    survey_type: SurveyType = SurveyType.other
    status: SurveyStatus = SurveyStatus.draft
    default_language: str = Field(default="en", min_length=2, max_length=10)


class SurveyUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    survey_type: Optional[SurveyType] = None
    status: Optional[SurveyStatus] = None
    default_language: Optional[str] = Field(None, min_length=2, max_length=10)


class SurveyResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    survey_type: SurveyType
    status: SurveyStatus
    default_language: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SurveyListResponse(BaseModel):
    items: list[SurveyResponse]
    total: int
    page: int
    page_size: int
    pages: int
