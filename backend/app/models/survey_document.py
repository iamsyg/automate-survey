from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, LargeBinary, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SurveyDocument(Base):
    __tablename__ = "survey_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    survey_id: Mapped[int] = mapped_column(ForeignKey("surveys.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    media_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(Integer)
    original_file: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)
    language: Mapped[str] = mapped_column(String(10))
    content_type: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    parse_key: Mapped[str] = mapped_column(String(36), default=lambda: str(uuid4()))
    extract_key: Mapped[str] = mapped_column(String(36), default=lambda: str(uuid4()))
    parse_job_id: Mapped[str | None] = mapped_column(String(100))
    extract_job_id: Mapped[str | None] = mapped_column(String(100))
    parse_result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    extraction: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    reviewed_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
