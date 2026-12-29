"""Store English translations alongside original conversation messages.

Revision ID: 0013_message_english_text
Revises: 0012_browser_session_polish
"""
from alembic import op
import sqlalchemy as sa

revision = "0013_message_english_text"
down_revision = "0012_browser_session_polish"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("conversation_messages", sa.Column("english_text", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("conversation_messages", "english_text")
