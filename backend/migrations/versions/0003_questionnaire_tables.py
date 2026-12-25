"""Add questionnaire and ordered question configuration.

Revision ID: 0003_questionnaire
Revises: 0002_respondents_groups
Create Date: 2026-12-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0003_questionnaire"
down_revision: Union[str, None] = "0002_respondents_groups"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    response_type = postgresql.ENUM(
        "text", "integer", "boolean", "choice",
        name="questionresponsetype", create_type=False,
    )
    applicable_to = postgresql.ENUM(
        "survey", "respondent",
        name="questionapplicableto", create_type=False,
    )
    bind = op.get_bind()
    response_type.create(bind, checkfirst=True)
    applicable_to.create(bind, checkfirst=True)

    op.create_table(
        "questionnaires",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("survey_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_questionnaires_id", "questionnaires", ["id"], unique=False)
    op.create_index("ix_questionnaires_survey_id", "questionnaires", ["survey_id"], unique=False)

    op.create_table(
        "questions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("questionnaire_id", sa.Integer(), nullable=False),
        sa.Column("question_key", sa.String(length=100), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("response_type", response_type, nullable=False),
        sa.Column("applicable_to", applicable_to, nullable=False),
        sa.Column("required", sa.Boolean(), nullable=False),
        sa.Column("validation_rules", sa.JSON(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["questionnaire_id"], ["questionnaires.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("questionnaire_id", "question_key", name="uq_questions_questionnaire_key"),
        sa.UniqueConstraint("questionnaire_id", "display_order", name="uq_questions_questionnaire_order"),
    )
    op.create_index("ix_questions_id", "questions", ["id"], unique=False)
    op.create_index("ix_questions_questionnaire_id", "questions", ["questionnaire_id"], unique=False)

    op.execute(
        """
        INSERT INTO questionnaires (survey_id, name, description)
        SELECT id, 'General Demo Questionnaire',
               'A fixed, general-purpose questionnaire used to preview supported question types. '
               'The question definitions can be changed in the backend demo configuration.'
        FROM surveys
        """
    )
    op.execute(
        """
        INSERT INTO questions (
            questionnaire_id, question_key, question_text, response_type,
            applicable_to, required, validation_rules, display_order
        )
        SELECT id, 'survey_topic', 'What is the primary topic of this survey?',
               'text', 'survey', TRUE, '{"min_length": 1, "max_length": 500}'::json, 1
        FROM questionnaires
        """
    )
    op.execute(
        """
        INSERT INTO questions (
            questionnaire_id, question_key, question_text, response_type,
            applicable_to, required, validation_rules, display_order
        )
        SELECT id, 'respondent_age', 'What is your age in years?',
               'integer', 'respondent', FALSE, '{"min": 0, "max": 120}'::json, 2
        FROM questionnaires
        """
    )
    op.execute(
        """
        INSERT INTO questions (
            questionnaire_id, question_key, question_text, response_type,
            applicable_to, required, validation_rules, display_order
        )
        SELECT id, 'consent_to_participate',
               'Do you agree to participate in this survey?',
               'boolean', 'respondent', TRUE, '{}'::json, 3
        FROM questionnaires
        """
    )
    op.execute(
        """
        INSERT INTO questions (
            questionnaire_id, question_key, question_text, response_type,
            applicable_to, required, validation_rules, display_order
        )
        SELECT id, 'contact_preference', 'How would you prefer to be contacted?',
               'choice', 'respondent', FALSE,
               '{"choices": ["Phone call", "Text message", "Email", "No preference"]}'::json,
               4
        FROM questionnaires
        """
    )


def downgrade() -> None:
    op.drop_index("ix_questions_questionnaire_id", table_name="questions")
    op.drop_index("ix_questions_id", table_name="questions")
    op.drop_table("questions")
    op.drop_index("ix_questionnaires_survey_id", table_name="questionnaires")
    op.drop_index("ix_questionnaires_id", table_name="questionnaires")
    op.drop_table("questionnaires")
    postgresql.ENUM(name="questionapplicableto", create_type=False).drop(
        op.get_bind(), checkfirst=True
    )
    postgresql.ENUM(name="questionresponsetype", create_type=False).drop(
        op.get_bind(), checkfirst=True
    )
