"""Create respondents, groups, and group memberships.

Revision ID: 0002_respondents_groups
Revises: 0001_create_surveys
Create Date: 2026-12-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_respondents_groups"
down_revision: Union[str, None] = "0001_create_surveys"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "respondents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("survey_id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("phone_number", sa.String(length=30), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("preferred_language", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_respondents_id", "respondents", ["id"], unique=False)
    op.create_index("ix_respondents_survey_id", "respondents", ["survey_id"], unique=False)

    op.create_table(
        "respondent_groups",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("survey_id", sa.Integer(), nullable=False),
        sa.Column("group_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_respondent_groups_id", "respondent_groups", ["id"], unique=False)
    op.create_index("ix_respondent_groups_survey_id", "respondent_groups", ["survey_id"], unique=False)

    op.create_table(
        "respondent_group_members",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("group_id", sa.Integer(), nullable=False),
        sa.Column("respondent_id", sa.Integer(), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["group_id"], ["respondent_groups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["respondent_id"], ["respondents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_respondent_group_members_id", "respondent_group_members", ["id"], unique=False)
    op.create_index("ix_respondent_group_members_group_id", "respondent_group_members", ["group_id"], unique=False)
    op.create_index("ix_respondent_group_members_respondent_id", "respondent_group_members", ["respondent_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_respondent_group_members_respondent_id", table_name="respondent_group_members")
    op.drop_index("ix_respondent_group_members_group_id", table_name="respondent_group_members")
    op.drop_index("ix_respondent_group_members_id", table_name="respondent_group_members")
    op.drop_table("respondent_group_members")

    op.drop_index("ix_respondent_groups_survey_id", table_name="respondent_groups")
    op.drop_index("ix_respondent_groups_id", table_name="respondent_groups")
    op.drop_table("respondent_groups")

    op.drop_index("ix_respondents_survey_id", table_name="respondents")
    op.drop_index("ix_respondents_id", table_name="respondents")
    op.drop_table("respondents")
