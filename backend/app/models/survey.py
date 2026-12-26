import enum
from datetime import datetime
from sqlalchemy import String, Text, Enum as SAEnum, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class SurveyType(str, enum.Enum):
    household = "household"
    individual = "individual"
    organisational = "organisational"
    other = "other"


class SurveyStatus(str, enum.Enum):
    draft = "draft"
    active = "active"
    paused = "paused"
    completed = "completed"
    archived = "archived"


class Survey(Base):
    __tablename__ = "surveys"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    survey_type: Mapped[SurveyType] = mapped_column(
        SAEnum(SurveyType, name="surveytype"), nullable=False, default=SurveyType.other
    )
    status: Mapped[SurveyStatus] = mapped_column(
        SAEnum(SurveyStatus, name="surveystatus"),
        nullable=False,
        default=SurveyStatus.draft,
    )
    default_language: Mapped[str] = mapped_column(
        String(10), nullable=False, default="en"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    questionnaires: Mapped[list["Questionnaire"]] = relationship(
        back_populates="survey", cascade="all, delete-orphan"
    )
    call_sessions: Mapped[list["CallSession"]] = relationship(
        back_populates="survey", cascade="all, delete-orphan"
    )
    review_audit_entries: Mapped[list["ReviewAuditEntry"]] = relationship(
        back_populates="survey", cascade="all, delete-orphan"
    )
