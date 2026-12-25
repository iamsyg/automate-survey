import enum
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class QuestionResponseType(str, enum.Enum):
    text = "text"
    integer = "integer"
    boolean = "boolean"
    choice = "choice"


class QuestionApplicableTo(str, enum.Enum):
    survey = "survey"
    respondent = "respondent"


class Questionnaire(Base):
    __tablename__ = "questionnaires"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    survey_id: Mapped[int] = mapped_column(
        ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    survey: Mapped["Survey"] = relationship(back_populates="questionnaires")
    questions: Mapped[list["Question"]] = relationship(
        back_populates="questionnaire",
        cascade="all, delete-orphan",
        order_by="Question.display_order",
    )


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint(
            "questionnaire_id", "question_key", name="uq_questions_questionnaire_key"
        ),
        UniqueConstraint(
            "questionnaire_id", "display_order", name="uq_questions_questionnaire_order"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    questionnaire_id: Mapped[int] = mapped_column(
        ForeignKey("questionnaires.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_key: Mapped[str] = mapped_column(String(100), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    response_type: Mapped[QuestionResponseType] = mapped_column(
        SAEnum(QuestionResponseType, name="questionresponsetype"), nullable=False
    )
    applicable_to: Mapped[QuestionApplicableTo] = mapped_column(
        SAEnum(QuestionApplicableTo, name="questionapplicableto"), nullable=False
    )
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    validation_rules: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)

    questionnaire: Mapped[Questionnaire] = relationship(back_populates="questions")
