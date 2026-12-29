import enum
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ReconciliationStatus(str, enum.Enum):
    consistent = "consistent"
    needs_clarification = "needs_clarification"
    incomplete = "incomplete"
    human_review = "human_review"


class ReconciliationRule(Base):
    __tablename__ = "reconciliation_rules"
    __table_args__ = (UniqueConstraint("question_id", "scope_key", name="uq_reconciliation_rule_scope"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    survey_id: Mapped[int] = mapped_column(ForeignKey("surveys.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    respondent_group_id: Mapped[int | None] = mapped_column(ForeignKey("respondent_groups.id", ondelete="CASCADE"), nullable=True)
    respondent_ids: Mapped[list[int] | None] = mapped_column(JSON, nullable=True)
    scope_key: Mapped[str] = mapped_column(String(80), nullable=False)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ReconciliationResult(Base):
    __tablename__ = "reconciliation_results"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    rule_id: Mapped[int] = mapped_column(ForeignKey("reconciliation_rules.id", ondelete="CASCADE"), unique=True, index=True)
    survey_id: Mapped[int] = mapped_column(ForeignKey("surveys.id", ondelete="CASCADE"), index=True)
    respondent_group_id: Mapped[int | None] = mapped_column(ForeignKey("respondent_groups.id", ondelete="CASCADE"), nullable=True, index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    status: Mapped[ReconciliationStatus] = mapped_column(SAEnum(ReconciliationStatus, name="reconciliationstatus"), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    compared_values: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    question: Mapped["Question"] = relationship()
    respondent_group: Mapped["RespondentGroup | None"] = relationship()
    sources: Mapped[list["ReconciliationSource"]] = relationship(back_populates="result", cascade="all, delete-orphan")


class ReconciliationSource(Base):
    __tablename__ = "reconciliation_sources"
    __table_args__ = (UniqueConstraint("result_id", "response_id", name="uq_reconciliation_source"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    result_id: Mapped[int] = mapped_column(ForeignKey("reconciliation_results.id", ondelete="CASCADE"), index=True)
    response_id: Mapped[int] = mapped_column(ForeignKey("responses.id", ondelete="CASCADE"), index=True)
    result: Mapped[ReconciliationResult] = relationship(back_populates="sources")
