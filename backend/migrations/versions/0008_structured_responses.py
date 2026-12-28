"""Store structured answers extracted from browser voice sessions.

Revision ID: 0008_structured_responses
Revises: 0007_browser_scheduled_sessions
Create Date: 2026-12-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0008_structured_responses"
down_revision: Union[str, None] = "0007_browser_scheduled_sessions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    response_status = postgresql.ENUM(
        "unconfirmed", "confirmed", "corrected", name="responsestatus", create_type=False
    )
    response_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "responses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("survey_id", sa.Integer(), nullable=False),
        sa.Column("respondent_id", sa.Integer(), nullable=True),
        sa.Column("respondent_group_id", sa.Integer(), nullable=True),
        sa.Column("call_session_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("raw_transcript", sa.Text(), nullable=False),
        sa.Column("extracted_value", sa.JSON(), nullable=False),
        sa.Column("confirmed_value", sa.JSON(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("status", response_status, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["call_session_id"], ["call_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["respondent_group_id"], ["respondent_groups.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["respondent_id"], ["respondents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("call_session_id", "question_id", name="uq_responses_call_question"),
    )
    op.create_index("ix_responses_id", "responses", ["id"], unique=False)
    op.create_index("ix_responses_survey_id", "responses", ["survey_id"], unique=False)
    op.create_index("ix_responses_respondent_id", "responses", ["respondent_id"], unique=False)
    op.create_index("ix_responses_respondent_group_id", "responses", ["respondent_group_id"], unique=False)
    op.create_index("ix_responses_call_session_id", "responses", ["call_session_id"], unique=False)
    op.create_index("ix_responses_question_id", "responses", ["question_id"], unique=False)
    op.create_index("ix_responses_survey_created", "responses", ["survey_id", "created_at"], unique=False)

    op.create_table(
        "response_corrections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("response_id", sa.Integer(), nullable=False),
        sa.Column("previous_value", sa.JSON(), nullable=True),
        sa.Column("corrected_value", sa.JSON(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["response_id"], ["responses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_response_corrections_id", "response_corrections", ["id"], unique=False)
    op.create_index("ix_response_corrections_response_id", "response_corrections", ["response_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_response_corrections_response_id", table_name="response_corrections")
    op.drop_index("ix_response_corrections_id", table_name="response_corrections")
    op.drop_table("response_corrections")
    op.drop_index("ix_responses_survey_created", table_name="responses")
    op.drop_index("ix_responses_question_id", table_name="responses")
    op.drop_index("ix_responses_call_session_id", table_name="responses")
    op.drop_index("ix_responses_respondent_group_id", table_name="responses")
    op.drop_index("ix_responses_respondent_id", table_name="responses")
    op.drop_index("ix_responses_survey_id", table_name="responses")
    op.drop_index("ix_responses_id", table_name="responses")
    op.drop_table("responses")
    postgresql.ENUM(name="responsestatus", create_type=False).drop(op.get_bind(), checkfirst=True)
