"""Add survey and call review audit history.

Revision ID: 0011_review_audits
Revises: 0010_clarification_requests
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0011_review_audits"
down_revision = "0010_clarification_requests"
branch_labels = None
depends_on = None


def upgrade():
    status = postgresql.ENUM("pending", "reviewed", "needs_verification", name="reviewstatus", create_type=False)
    status.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "review_audits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("survey_id", sa.Integer(), sa.ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False),
        sa.Column("call_session_id", sa.Integer(), sa.ForeignKey("call_sessions.id", ondelete="CASCADE")),
        sa.Column("previous_status", status, nullable=False),
        sa.Column("status", status, nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("reviewer", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_review_audits_survey_id", "review_audits", ["survey_id"])
    op.create_index("ix_review_audits_scope", "review_audits", ["survey_id", "call_session_id", "id"])


def downgrade():
    op.drop_table("review_audits")
    postgresql.ENUM(name="reviewstatus", create_type=False).drop(op.get_bind(), checkfirst=True)
