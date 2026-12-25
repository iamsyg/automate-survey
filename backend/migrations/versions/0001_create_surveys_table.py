"""Create the surveys table.

Revision ID: 0001_create_surveys
Revises:
Create Date: 2026-12-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0001_create_surveys"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    survey_type = postgresql.ENUM(
        "household", "individual", "organisational", "other", name="surveytype", create_type=False
    )
    survey_status = postgresql.ENUM(
        "draft", "active", "paused", "completed", "archived", name="surveystatus", create_type=False
    )
    survey_type.create(bind, checkfirst=True)
    survey_status.create(bind, checkfirst=True)

    op.create_table(
        "surveys",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("survey_type", survey_type, nullable=False),
        sa.Column("status", survey_status, nullable=False),
        sa.Column("default_language", sa.String(length=10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_surveys_id", "surveys", ["id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_surveys_id", table_name="surveys")
    op.drop_table("surveys")
    survey_status = postgresql.ENUM(name="surveystatus", create_type=False)
    survey_type = postgresql.ENUM(name="surveytype", create_type=False)
    survey_status.drop(op.get_bind(), checkfirst=True)
    survey_type.drop(op.get_bind(), checkfirst=True)
