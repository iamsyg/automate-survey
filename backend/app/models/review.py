import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ReviewStatus(str, enum.Enum):
    pending = "pending"
    reviewed = "reviewed"
    needs_verification = "needs_verification"


class ReviewAudit(Base):
    __tablename__ = "review_audits"
    __table_args__ = (Index("ix_review_audits_scope", "survey_id", "call_session_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    survey_id: Mapped[int] = mapped_column(ForeignKey("surveys.id", ondelete="CASCADE"), index=True)
    # A null call identifies the survey-level review.
    call_session_id: Mapped[int | None] = mapped_column(ForeignKey("call_sessions.id", ondelete="CASCADE"))
    previous_status: Mapped[ReviewStatus] = mapped_column(SAEnum(ReviewStatus, name="reviewstatus"))
    status: Mapped[ReviewStatus] = mapped_column(SAEnum(ReviewStatus, name="reviewstatus"))
    note: Mapped[str | None] = mapped_column(Text)
    reviewer: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
