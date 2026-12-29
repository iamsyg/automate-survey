import enum
import secrets
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CallType(str, enum.Enum):
    survey = "survey"
    follow_up = "follow_up"


class CallStatus(str, enum.Enum):
    scheduled = "scheduled"
    available = "available"
    accepted = "accepted"
    declined = "declined"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    stopped = "stopped"


class CallSession(Base):
    __tablename__ = "call_sessions"
    __table_args__ = (
        CheckConstraint(
            "(respondent_id IS NOT NULL AND respondent_group_id IS NULL) OR "
            "(respondent_id IS NULL AND respondent_group_id IS NOT NULL)",
            name="ck_call_sessions_exactly_one_target",
        ),
        Index("ix_call_sessions_due", "status", "scheduled_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    survey_id: Mapped[int] = mapped_column(
        ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False, index=True
    )
    respondent_id: Mapped[int | None] = mapped_column(
        ForeignKey("respondents.id", ondelete="CASCADE"), nullable=True, index=True
    )
    respondent_group_id: Mapped[int | None] = mapped_column(
        ForeignKey("respondent_groups.id", ondelete="CASCADE"), nullable=True, index=True
    )
    call_type: Mapped[CallType] = mapped_column(
        SAEnum(CallType, name="calltype"), nullable=False
    )
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    invite_token: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True,
        default=lambda: secrets.token_urlsafe(32),
    )
    status: Mapped[CallStatus] = mapped_column(
        SAEnum(CallStatus, name="callstatus"), nullable=False, default=CallStatus.scheduled
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    survey: Mapped["Survey"] = relationship(back_populates="call_sessions")
    respondent: Mapped["Respondent | None"] = relationship(back_populates="call_sessions")
    respondent_group: Mapped["RespondentGroup | None"] = relationship(
        back_populates="call_sessions"
    )

    @property
    def duration_seconds(self) -> int | None:
        if self.started_at is None or self.completed_at is None:
            return None
        return max(0, int((self.completed_at - self.started_at).total_seconds()))
