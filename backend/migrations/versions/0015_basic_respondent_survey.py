"""Add the three-question profile to surveys using the legacy demo questionnaire.

Existing questionnaires and sessions remain available for historical records.

Revision ID: 0015_basic_respondent_survey
Revises: 0014_survey_documents
"""
import json

from alembic import op
import sqlalchemy as sa

revision = "0015_basic_respondent_survey"
down_revision = "0014_survey_documents"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    surveys = connection.execute(sa.text("""
        SELECT DISTINCT q.survey_id FROM questionnaires q
        WHERE q.name = 'General Demo Questionnaire'
          AND NOT EXISTS (
            SELECT 1 FROM questionnaires b
            WHERE b.survey_id = q.survey_id AND b.name = 'Basic respondent survey'
          )
    """)).scalars().all()
    for survey_id in surveys:
        questionnaire_id = connection.execute(sa.text("""
            INSERT INTO questionnaires (survey_id, name, description)
            VALUES (:survey_id, 'Basic respondent survey', 'Collects the respondent''s name, age and self-described gender.')
            RETURNING id
        """), {"survey_id": survey_id}).scalar_one()
        for order, key, question, response_type, rules in (
            (1, "respondent_name", "What's your name?", "text", {"min_length": 1, "max_length": 100}),
            (2, "respondent_age", "What's your age?", "integer", {"min": 0, "max": 120}),
            (3, "respondent_gender", "What's your gender?", "text", {"min_length": 1, "max_length": 100}),
        ):
            connection.execute(sa.text("""
                INSERT INTO questions
                  (questionnaire_id, question_key, question_text, response_type, applicable_to,
                   required, validation_rules, display_order)
                VALUES (:questionnaire_id, :key, :question, CAST(:response_type AS questionresponsetype),
                        'respondent'::questionapplicableto, TRUE, CAST(:rules AS json), :display_order)
            """), {"questionnaire_id": questionnaire_id, "key": key, "question": question,
                   "response_type": response_type, "rules": json.dumps(rules), "display_order": order})


def downgrade():
    # Preserve questionnaires that may already have sessions or responses.
    pass
