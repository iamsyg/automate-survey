"""Add append-only survey review audit records.

Revision ID: 0005_review_audit
Revises: 0004_call_sessions
Create Date: 2026-12-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0005_review_audit"
down_revision: Union[str, None] = "0004_call_sessions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    review_status = postgresql.ENUM(
        "pending", "reviewed", "needs_verification", name="reviewstatus", create_type=False
    )
    review_status.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "review_audit_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("survey_id", sa.Integer(), nullable=False),
        sa.Column("status", review_status, nullable=False),
        sa.Column("reviewer_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_review_audit_entries_survey_id", "review_audit_entries", ["survey_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_review_audit_entries_survey_id", table_name="review_audit_entries")
    op.drop_table("review_audit_entries")
    postgresql.ENUM(name="reviewstatus", create_type=False).drop(op.get_bind(), checkfirst=True)
