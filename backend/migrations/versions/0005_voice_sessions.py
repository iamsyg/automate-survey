"""Add voice_sessions and conversation_messages tables.

Revision ID: 0005_voice_sessions
Revises: 0004_call_sessions
Create Date: 2026-12-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0005_voice_sessions"
down_revision: Union[str, None] = "0004_call_sessions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    conversation_state = postgresql.ENUM(
        "INITIAL_GREETING", "LANGUAGE_SELECTION", "PURPOSE_AND_CONSENT",
        "QUESTIONNAIRE", "ANSWER_CAPTURE", "ANSWER_CONFIRMATION", "COMPLETED",
        name="conversationstate", create_type=False,
    )
    voice_session_status = postgresql.ENUM(
        "active", "completed", "error", "abandoned",
        name="voicesessionstatus", create_type=False,
    )
    message_role = postgresql.ENUM(
        "agent", "respondent", "system",
        name="messagerole", create_type=False,
    )
    conversation_state.create(bind, checkfirst=True)
    voice_session_status.create(bind, checkfirst=True)
    message_role.create(bind, checkfirst=True)

    op.create_table(
        "voice_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("survey_id", sa.Integer(), nullable=False),
        sa.Column("questionnaire_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(length=10), nullable=False),
        sa.Column("state", conversation_state, nullable=False),
        sa.Column("current_question_index", sa.Integer(), nullable=False),
        sa.Column("status", voice_session_status, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["questionnaire_id"], ["questionnaires.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_voice_sessions_id", "voice_sessions", ["id"], unique=False)
    op.create_index("ix_voice_sessions_survey_id", "voice_sessions", ["survey_id"], unique=False)

    op.create_table(
        "conversation_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("role", message_role, nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("question_key", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["voice_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_conversation_messages_id", "conversation_messages", ["id"], unique=False)
    op.create_index("ix_conversation_messages_session_id", "conversation_messages", ["session_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_conversation_messages_session_id", table_name="conversation_messages")
    op.drop_index("ix_conversation_messages_id", table_name="conversation_messages")
    op.drop_table("conversation_messages")
    op.drop_index("ix_voice_sessions_survey_id", table_name="voice_sessions")
    op.drop_index("ix_voice_sessions_id", table_name="voice_sessions")
    op.drop_table("voice_sessions")
    postgresql.ENUM(name="messagerole", create_type=False).drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="voicesessionstatus", create_type=False).drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="conversationstate", create_type=False).drop(op.get_bind(), checkfirst=True)
