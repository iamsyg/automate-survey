import enum
from datetime import datetime
from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class VoiceSessionStatus(str, enum.Enum):
    active = "active"
    completed = "completed"
    error = "error"
    abandoned = "abandoned"


class ConversationState(str, enum.Enum):
    INITIAL_GREETING = "INITIAL_GREETING"
    LANGUAGE_SELECTION = "LANGUAGE_SELECTION"
    PURPOSE_AND_CONSENT = "PURPOSE_AND_CONSENT"
    QUESTIONNAIRE = "QUESTIONNAIRE"
    ANSWER_CAPTURE = "ANSWER_CAPTURE"
    ANSWER_CONFIRMATION = "ANSWER_CONFIRMATION"
    COMPLETED = "COMPLETED"


class MessageRole(str, enum.Enum):
    agent = "agent"
    respondent = "respondent"
    system = "system"


class VoiceSession(Base):
    __tablename__ = "voice_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    survey_id: Mapped[int] = mapped_column(
        ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False, index=True
    )
    questionnaire_id: Mapped[int] = mapped_column(
        ForeignKey("questionnaires.id", ondelete="CASCADE"), nullable=False, index=True
    )
    call_session_id: Mapped[int | None] = mapped_column(
        ForeignKey("call_sessions.id", ondelete="SET NULL"), nullable=True, unique=True, index=True
    )
    language: Mapped[str] = mapped_column(String(10), nullable=False, default="en-IN")
    state: Mapped[ConversationState] = mapped_column(
        SAEnum(ConversationState, name="conversationstate"),
        nullable=False,
        default=ConversationState.INITIAL_GREETING,
    )
    current_question_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[VoiceSessionStatus] = mapped_column(
        SAEnum(VoiceSessionStatus, name="voicesessionstatus"),
        nullable=False,
        default=VoiceSessionStatus.active,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    messages: Mapped[list["ConversationMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="ConversationMessage.id"
    )


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("voice_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[MessageRole] = mapped_column(
        SAEnum(MessageRole, name="messagerole"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    english_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    question_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    session: Mapped["VoiceSession"] = relationship(back_populates="messages")
