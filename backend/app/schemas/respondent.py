from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.respondent import RespondentStatus


class RespondentCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255)
    phone_number: Optional[str] = Field(None, min_length=1, max_length=30)
    email: Optional[str] = Field(None, max_length=255)
    preferred_language: str = Field(default="en", min_length=2, max_length=10)
    status: RespondentStatus = RespondentStatus.active


class RespondentUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    phone_number: Optional[str] = Field(None, min_length=1, max_length=30)
    email: Optional[str] = Field(None, max_length=255)
    preferred_language: Optional[str] = Field(None, min_length=2, max_length=10)
    status: Optional[RespondentStatus] = None


class RespondentResponse(BaseModel):
    id: int
    survey_id: int
    full_name: str
    phone_number: Optional[str]
    email: Optional[str]
    preferred_language: str
    status: RespondentStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Groups ---

class GroupCreate(BaseModel):
    group_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


class GroupMemberResponse(BaseModel):
    respondent_id: int
    is_primary: bool
    respondent: RespondentResponse

    model_config = {"from_attributes": True}


class GroupResponse(BaseModel):
    id: int
    survey_id: int
    group_name: str
    description: Optional[str]
    created_at: datetime
    members: list[GroupMemberResponse] = []

    model_config = {"from_attributes": True}


class AddMemberRequest(BaseModel):
    respondent_id: int
    is_primary: bool = False
