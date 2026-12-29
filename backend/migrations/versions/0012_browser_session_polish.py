"""Allow browser-only respondents and record stopped sessions.

Revision ID: 0012_browser_session_polish
Revises: 0011_review_audits
"""
from alembic import op
import sqlalchemy as sa

revision = "0012_browser_session_polish"
down_revision = "0011_review_audits"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("respondents", "phone_number", existing_type=sa.String(30), nullable=True)
    op.execute("ALTER TYPE callstatus ADD VALUE IF NOT EXISTS 'stopped'")


def downgrade():
    # Older versions cannot represent a stopped session or a missing phone.
    # Refuse to invent phone numbers for existing respondents.
    connection = op.get_bind()
    if connection.scalar(sa.text("SELECT count(*) FROM respondents WHERE phone_number IS NULL")):
        raise RuntimeError("Populate missing phone numbers before downgrading.")
    op.alter_column("respondents", "phone_number", existing_type=sa.String(30), nullable=False)
    op.execute("UPDATE call_sessions SET status = 'cancelled' WHERE status::text = 'stopped'")
    # PostgreSQL retains the unused enum label until the enum is rebuilt.
