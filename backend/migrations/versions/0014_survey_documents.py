"""Store scanned survey documents and flexible extraction data as JSONB.

Revision ID: 0014_survey_documents
Revises: 0013_message_english_text
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0014_survey_documents"
down_revision = "0013_message_english_text"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "survey_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("survey_id", sa.Integer(), sa.ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("media_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("original_file", sa.LargeBinary(), nullable=False),
        sa.Column("language", sa.String(10), nullable=False),
        sa.Column("content_type", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("parse_key", sa.String(36), nullable=False),
        sa.Column("extract_key", sa.String(36), nullable=False),
        sa.Column("parse_job_id", sa.String(100)),
        sa.Column("extract_job_id", sa.String(100)),
        sa.Column("parse_result", postgresql.JSONB()),
        sa.Column("extraction", postgresql.JSONB()),
        sa.Column("reviewed_data", postgresql.JSONB()),
        sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_survey_documents_survey_id", "survey_documents", ["survey_id"])
    op.create_index("ix_survey_documents_status", "survey_documents", ["status"])


def downgrade():
    op.drop_table("survey_documents")
