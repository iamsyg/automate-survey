"""Add configured reconciliation rules, results and source links.

Revision ID: 0009_response_reconciliation
Revises: 0008_structured_responses
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0009_response_reconciliation"
down_revision = "0008_structured_responses"
branch_labels = None
depends_on = None


def upgrade():
    status = postgresql.ENUM("consistent", "needs_clarification", "incomplete", "human_review",
                             name="reconciliationstatus", create_type=False)
    status.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "reconciliation_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("survey_id", sa.Integer(), sa.ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("respondent_group_id", sa.Integer(), sa.ForeignKey("respondent_groups.id", ondelete="CASCADE")),
        sa.Column("respondent_ids", sa.JSON()),
        sa.Column("scope_key", sa.String(80), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("question_id", "scope_key", name="uq_reconciliation_rule_scope"),
    )
    op.create_table(
        "reconciliation_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("rule_id", sa.Integer(), sa.ForeignKey("reconciliation_rules.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("survey_id", sa.Integer(), sa.ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False),
        sa.Column("respondent_group_id", sa.Integer(), sa.ForeignKey("respondent_groups.id", ondelete="CASCADE")),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", status, nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("compared_values", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_table(
        "reconciliation_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("result_id", sa.Integer(), sa.ForeignKey("reconciliation_results.id", ondelete="CASCADE"), nullable=False),
        sa.Column("response_id", sa.Integer(), sa.ForeignKey("responses.id", ondelete="CASCADE"), nullable=False),
        sa.UniqueConstraint("result_id", "response_id", name="uq_reconciliation_source"),
    )
    for table, columns in {
        "reconciliation_rules": ["id", "survey_id", "question_id"],
        "reconciliation_results": ["id", "survey_id", "respondent_group_id", "question_id"],
        "reconciliation_sources": ["result_id", "response_id"],
    }.items():
        for column in columns:
            op.create_index(f"ix_{table}_{column}", table, [column])


def downgrade():
    op.drop_table("reconciliation_sources")
    op.drop_table("reconciliation_results")
    op.drop_table("reconciliation_rules")
    postgresql.ENUM(name="reconciliationstatus", create_type=False).drop(op.get_bind(), checkfirst=True)
