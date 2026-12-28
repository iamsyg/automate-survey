import enum
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum as SAEnum, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ResponseStatus(str, enum.Enum):
    unconfirmed = "unconfirmed"
    confirmed = "confirmed"
    corrected = "corrected"


class SurveyResponse(Base):
    __tablename__ = "responses"
    __table_args__ = (
        UniqueConstraint("call_session_id", "question_id", name="uq_responses_call_question"),
        Index("ix_responses_survey_created", "survey_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    survey_id: Mapped[int] = mapped_column(ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False, index=True)
    respondent_id: Mapped[int | None] = mapped_column(ForeignKey("respondents.id", ondelete="SET NULL"), nullable=True, index=True)
    respondent_group_id: Mapped[int | None] = mapped_column(ForeignKey("respondent_groups.id", ondelete="SET NULL"), nullable=True, index=True)
    call_session_id: Mapped[int] = mapped_column(ForeignKey("call_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False, index=True)
    raw_transcript: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    confirmed_value: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[ResponseStatus] = mapped_column(SAEnum(ResponseStatus, name="responsestatus"), nullable=False, default=ResponseStatus.unconfirmed)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    question: Mapped["Question"] = relationship()
    respondent: Mapped["Respondent | None"] = relationship()
    respondent_group: Mapped["RespondentGroup | None"] = relationship()
    corrections: Mapped[list["ResponseCorrection"]] = relationship(
        back_populates="response", cascade="all, delete-orphan", order_by="ResponseCorrection.id"
    )


class ResponseCorrection(Base):
    __tablename__ = "response_corrections"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    response_id: Mapped[int] = mapped_column(ForeignKey("responses.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_value: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    corrected_value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    response: Mapped[SurveyResponse] = relationship(back_populates="corrections")
