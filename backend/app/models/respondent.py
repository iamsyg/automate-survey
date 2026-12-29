import enum
from datetime import datetime
from sqlalchemy import String, ForeignKey, Boolean, DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class RespondentStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    opted_out = "opted_out"


class Respondent(Base):
    __tablename__ = "respondents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    survey_id: Mapped[int] = mapped_column(
        ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(10), nullable=False, default="en")
    status: Mapped[RespondentStatus] = mapped_column(
        String(20), nullable=False, default=RespondentStatus.active
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    group_memberships: Mapped[list["RespondentGroupMember"]] = relationship(
        back_populates="respondent", cascade="all, delete-orphan"
    )
    call_sessions: Mapped[list["CallSession"]] = relationship(
        back_populates="respondent", cascade="all, delete-orphan"
    )


class RespondentGroup(Base):
    __tablename__ = "respondent_groups"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    survey_id: Mapped[int] = mapped_column(
        ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False, index=True
    )
    group_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    members: Mapped[list["RespondentGroupMember"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )
    call_sessions: Mapped[list["CallSession"]] = relationship(
        back_populates="respondent_group", cascade="all, delete-orphan"
    )


class RespondentGroupMember(Base):
    __tablename__ = "respondent_group_members"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    group_id: Mapped[int] = mapped_column(
        ForeignKey("respondent_groups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    respondent_id: Mapped[int] = mapped_column(
        ForeignKey("respondents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    group: Mapped["RespondentGroup"] = relationship(back_populates="members")
    respondent: Mapped["Respondent"] = relationship(back_populates="group_memberships")
