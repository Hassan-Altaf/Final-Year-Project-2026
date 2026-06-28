"""initial conversation schema: session, message

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "conversation"
STATUSES = ("ACTIVE", "COMPLETED", "ABANDONED")


def upgrade() -> None:
    op.create_table(
        "session",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("domain", sa.String(length=50), nullable=False),
        sa.Column("language", sa.String(length=2), server_default="en", nullable=False),
        sa.Column("complaint_type", sa.String(length=50), nullable=True),
        sa.Column("stage", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=True),
        sa.Column("collected", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_session"),
        sa.CheckConstraint("status IN ('" + "','".join(STATUSES) + "')", name="ck_session_status"),
        schema=SCHEMA,
    )
    op.create_index("ix_session_org_id", "session", ["org_id"], schema=SCHEMA)

    op.create_table(
        "message",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_message"),
        sa.ForeignKeyConstraint(
            ["session_id"],
            [f"{SCHEMA}.session.id"],
            name="fk_message_session_id_session",
            ondelete="CASCADE",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_message_session_id", "message", ["session_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_message_session_id", table_name="message", schema=SCHEMA)
    op.drop_table("message", schema=SCHEMA)
    op.drop_index("ix_session_org_id", table_name="session", schema=SCHEMA)
    op.drop_table("session", schema=SCHEMA)
