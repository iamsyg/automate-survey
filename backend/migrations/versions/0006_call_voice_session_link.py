"""Link voice transcripts to telephone call sessions.

Revision ID: 0006_call_voice_session_link
Revises: 0005_voice_sessions
Create Date: 2026-12-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_call_voice_session_link"
down_revision: Union[str, None] = "0005_voice_sessions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("voice_sessions", sa.Column("call_session_id", sa.Integer(), nullable=True))
    op.create_index(
        "ix_voice_sessions_call_session_id", "voice_sessions", ["call_session_id"], unique=True
    )
    op.create_foreign_key(
        "fk_voice_sessions_call_session_id_call_sessions",
        "voice_sessions",
        "call_sessions",
        ["call_session_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_voice_sessions_call_session_id_call_sessions", "voice_sessions", type_="foreignkey"
    )
    op.drop_index("ix_voice_sessions_call_session_id", table_name="voice_sessions")
    op.drop_column("voice_sessions", "call_session_id")
