from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, model_validator

from app.models.reconciliation import ReconciliationStatus


class ReconciliationRuleCreate(BaseModel):
    question_id: int = Field(gt=0)
    respondent_group_id: int | None = Field(default=None, gt=0)
    respondent_ids: list[int] | None = None

    @model_validator(mode="after")
    def validate_scope(self):
        if (self.respondent_group_id is None) == (self.respondent_ids is None):
            raise ValueError("Select a group or an explicit set of respondents.")
        if self.respondent_ids is not None and (
            len(self.respondent_ids) < 2 or len(set(self.respondent_ids)) != len(self.respondent_ids)
            or any(type(value) is not int or value < 1 for value in self.respondent_ids)
        ):
            raise ValueError("Select at least two distinct respondent IDs.")
        return self


class ReconciliationRuleOut(BaseModel):
    id: int
    survey_id: int
    question_id: int
    respondent_group_id: int | None
    respondent_ids: list[int] | None
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ComparedValue(BaseModel):
    respondent_id: int
    respondent_name: str
    response_id: int | None
    value: str | int | bool | None


class ReconciliationOut(BaseModel):
    id: int
    survey_id: int
    respondent_group_id: int | None
    respondent_group_name: str | None
    question_id: int
    question_key: str
    question_text: str
    status: ReconciliationStatus
    explanation: str
    compared_values: list[ComparedValue]
    created_at: datetime
    updated_at: datetime


class ReconciliationListOut(BaseModel):
    items: list[ReconciliationOut]
    total: int
    page: int
    page_size: int
    pages: int
