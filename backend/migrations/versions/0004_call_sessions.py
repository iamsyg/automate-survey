"""Add scheduled call sessions.

Revision ID: 0004_call_sessions
Revises: 0003_questionnaire
Create Date: 2026-12-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0004_call_sessions"
down_revision: Union[str, None] = "0003_questionnaire"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    call_type = postgresql.ENUM("survey", "follow_up", name="calltype", create_type=False)
    call_status = postgresql.ENUM(
        "scheduled", "initiated", "ringing", "in_progress", "completed", "failed", "cancelled",
        name="callstatus", create_type=False,
    )
    bind = op.get_bind()
    call_type.create(bind, checkfirst=True)
    call_status.create(bind, checkfirst=True)

    op.create_table(
        "call_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("survey_id", sa.Integer(), nullable=False),
        sa.Column("respondent_id", sa.Integer(), nullable=True),
        sa.Column("respondent_group_id", sa.Integer(), nullable=True),
        sa.Column("call_type", call_type, nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", call_status, nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("provider_call_id", sa.String(length=255), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "(respondent_id IS NOT NULL AND respondent_group_id IS NULL) OR "
            "(respondent_id IS NULL AND respondent_group_id IS NOT NULL)",
            name="ck_call_sessions_exactly_one_target",
        ),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["respondent_id"], ["respondents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["respondent_group_id"], ["respondent_groups.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_call_sessions_id", "call_sessions", ["id"], unique=False)
    op.create_index("ix_call_sessions_survey_id", "call_sessions", ["survey_id"], unique=False)
    op.create_index("ix_call_sessions_respondent_id", "call_sessions", ["respondent_id"], unique=False)
    op.create_index("ix_call_sessions_respondent_group_id", "call_sessions", ["respondent_group_id"], unique=False)
    op.create_index("ix_call_sessions_due", "call_sessions", ["status", "scheduled_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_call_sessions_due", table_name="call_sessions")
    op.drop_index("ix_call_sessions_respondent_group_id", table_name="call_sessions")
    op.drop_index("ix_call_sessions_respondent_id", table_name="call_sessions")
    op.drop_index("ix_call_sessions_survey_id", table_name="call_sessions")
    op.drop_index("ix_call_sessions_id", table_name="call_sessions")
    op.drop_table("call_sessions")
    postgresql.ENUM(name="callstatus", create_type=False).drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="calltype", create_type=False).drop(op.get_bind(), checkfirst=True)
