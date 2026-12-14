"""Initial schema: users, startup_sessions, conversation_messages

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-14
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "startup_sessions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("guest_id", sa.String(length=120), nullable=True),
        sa.Column("niche", sa.String(length=255), nullable=False),
        sa.Column("normalized_niche", sa.String(length=255), nullable=False),
        sa.Column("strategic_angle", sa.String(length=120), nullable=False),
        sa.Column("startup_name", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("tagline", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("venture_score", sa.Integer(), nullable=False, server_default="75"),
        sa.Column("workflow_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("meta_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("is_starred", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_startup_sessions_user_id", "startup_sessions", ["user_id"])
    op.create_index("ix_startup_sessions_guest_id", "startup_sessions", ["guest_id"])
    op.create_index("ix_startup_sessions_niche", "startup_sessions", ["niche"])
    op.create_index("ix_startup_sessions_normalized_niche", "startup_sessions", ["normalized_niche"])

    op.create_table(
        "conversation_messages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("session_id", sa.String(length=36), sa.ForeignKey("startup_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_conversation_messages_session_id", "conversation_messages", ["session_id"])


def downgrade() -> None:
    op.drop_table("conversation_messages")
    op.drop_table("startup_sessions")
    op.drop_table("users")
