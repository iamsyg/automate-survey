import re
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.questionnaire import QuestionApplicableTo, QuestionResponseType


class QuestionResponse(BaseModel):
    id: int
    questionnaire_id: int
    question_key: str = Field(min_length=1, max_length=100)
    question_text: str = Field(min_length=1)
    response_type: QuestionResponseType
    applicable_to: QuestionApplicableTo
    required: bool
    validation_rules: dict[str, Any]
    display_order: int = Field(ge=1)

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def validate_configuration(self) -> "QuestionResponse":
        if not re.fullmatch(r"[a-z][a-z0-9_]*", self.question_key):
            raise ValueError("question_key must use lowercase letters, digits, and underscores")

        rules = self.validation_rules
        allowed = {
            QuestionResponseType.text: {"min_length", "max_length"},
            QuestionResponseType.integer: {"min", "max"},
            QuestionResponseType.boolean: set(),
            QuestionResponseType.choice: {"choices"},
        }[self.response_type]
        unexpected = set(rules) - allowed
        if unexpected:
            raise ValueError(
                f"validation_rules has unsupported keys for {self.response_type.value}: "
                f"{', '.join(sorted(unexpected))}"
            )

        if self.response_type == QuestionResponseType.choice:
            choices = rules.get("choices")
            if (
                not isinstance(choices, list)
                or not choices
                or any(not isinstance(choice, str) or not choice.strip() for choice in choices)
                or len(set(choices)) != len(choices)
            ):
                raise ValueError("choice questions require a non-empty list of unique strings")
            return self

        numeric_keys = allowed
        for key in numeric_keys:
            if key in rules and (type(rules[key]) is not int or rules[key] < 0):
                raise ValueError(f"{key} must be a non-negative integer")

        lower_key, upper_key = (
            ("min_length", "max_length")
            if self.response_type == QuestionResponseType.text
            else ("min", "max")
        )
        lower = rules.get(lower_key)
        upper = rules.get(upper_key)
        if lower is not None and upper is not None and lower > upper:
            raise ValueError(f"{lower_key} cannot be greater than {upper_key}")
        return self


class QuestionnaireResponse(BaseModel):
    id: int
    survey_id: int
    name: str = Field(min_length=1, max_length=255)
    description: str | None
    created_at: datetime
    updated_at: datetime
    questions: list[QuestionResponse]

    model_config = ConfigDict(from_attributes=True)
