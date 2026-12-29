"""Add clarification requests and follow-up session links.

Revision ID: 0010_clarification_requests
Revises: 0009_response_reconciliation
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0010_clarification_requests"
down_revision = "0009_response_reconciliation"
branch_labels = None
depends_on = None


def upgrade():
    status = postgresql.ENUM("pending", "scheduled", "completed", "resolved", "cancelled",
                             name="clarificationstatus", create_type=False)
    status.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "clarifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("survey_id", sa.Integer(), sa.ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reconciliation_id", sa.Integer(), sa.ForeignKey("reconciliation_results.id", ondelete="CASCADE"), nullable=False),
        sa.Column("respondent_id", sa.Integer(), sa.ForeignKey("respondents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_response_id", sa.Integer(), sa.ForeignKey("responses.id", ondelete="SET NULL")),
        sa.Column("answer_response_id", sa.Integer(), sa.ForeignKey("responses.id", ondelete="SET NULL")),
        sa.Column("call_session_id", sa.Integer(), sa.ForeignKey("call_sessions.id", ondelete="SET NULL"), unique=True),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("status", status, nullable=False),
        sa.Column("active_key", sa.String(80), unique=True),
        sa.Column("resolution_note", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
    )
    for column in ("id", "survey_id", "reconciliation_id", "respondent_id"):
        op.create_index(f"ix_clarifications_{column}", "clarifications", [column])


def downgrade():
    op.drop_table("clarifications")
    postgresql.ENUM(name="clarificationstatus", create_type=False).drop(op.get_bind(), checkfirst=True)
