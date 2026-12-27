"""Replace phone-provider fields with respondent browser invitations.

Revision ID: 0007_browser_scheduled_sessions
Revises: 0006_call_voice_session_link
Create Date: 2026-12-27
"""

import secrets
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0007_browser_scheduled_sessions"
down_revision: Union[str, None] = "0006_call_voice_session_link"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    op.add_column("call_sessions", sa.Column("invite_token", sa.String(length=64), nullable=True))
    rows = bind.execute(sa.text("SELECT id FROM call_sessions")).scalars().all()
    for call_id in rows:
        bind.execute(
            sa.text("UPDATE call_sessions SET invite_token = :token WHERE id = :id"),
            {"token": secrets.token_urlsafe(32), "id": call_id},
        )
    op.alter_column("call_sessions", "invite_token", nullable=False)
    op.create_index("ix_call_sessions_invite_token", "call_sessions", ["invite_token"], unique=True)
    op.drop_column("call_sessions", "provider_call_id")
    op.drop_column("call_sessions", "provider")

    op.execute("ALTER TYPE callstatus RENAME TO callstatus_telephony_old")
    browser_status = postgresql.ENUM(
        "scheduled", "available", "accepted", "declined", "in_progress",
        "completed", "failed", "cancelled", name="callstatus",
    )
    browser_status.create(bind, checkfirst=False)
    op.execute(
        """ALTER TABLE call_sessions ALTER COLUMN status TYPE callstatus USING
        (CASE status::text
            WHEN 'initiated' THEN 'available'
            WHEN 'ringing' THEN 'available'
            ELSE status::text
        END)::callstatus"""
    )
    op.execute("DROP TYPE callstatus_telephony_old")


def downgrade() -> None:
    bind = op.get_bind()
    op.add_column(
        "call_sessions",
        sa.Column("provider", sa.String(length=50), nullable=False, server_default="mock"),
    )
    op.add_column("call_sessions", sa.Column("provider_call_id", sa.String(length=255), nullable=True))
    op.drop_index("ix_call_sessions_invite_token", table_name="call_sessions")
    op.drop_column("call_sessions", "invite_token")

    op.execute("ALTER TYPE callstatus RENAME TO callstatus_browser_new")
    telephony_status = postgresql.ENUM(
        "scheduled", "initiated", "ringing", "in_progress", "completed", "failed", "cancelled",
        name="callstatus",
    )
    telephony_status.create(bind, checkfirst=False)
    op.execute(
        """ALTER TABLE call_sessions ALTER COLUMN status TYPE callstatus USING
        (CASE status::text
            WHEN 'available' THEN 'scheduled'
            WHEN 'accepted' THEN 'in_progress'
            WHEN 'declined' THEN 'cancelled'
            ELSE status::text
        END)::callstatus"""
    )
    op.execute("DROP TYPE callstatus_browser_new")
