"""initial notification schema: notification

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "notification"
CHANNELS = ("sms", "email")
STATUSES = ("sent", "failed", "mock")


def upgrade() -> None:
    op.create_table(
        "notification",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.String(length=64), nullable=False),
        sa.Column("complaint_id", sa.String(length=20), nullable=True),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("recipient", sa.String(length=160), nullable=False),
        sa.Column("channel", sa.String(length=10), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("language", sa.String(length=5), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_notification"),
        sa.CheckConstraint("channel IN ('" + "','".join(CHANNELS) + "')", name="ck_notification_channel_valid"),
        sa.CheckConstraint("status IN ('" + "','".join(STATUSES) + "')", name="ck_notification_status_valid"),
        sa.UniqueConstraint("event_id", "recipient", "channel", name="uq_notification_event_id"),
        schema=SCHEMA,
    )
    op.create_index("ix_notification_event_id", "notification", ["event_id"], schema=SCHEMA)
    op.create_index("ix_notification_complaint_id", "notification", ["complaint_id"], schema=SCHEMA)
    op.create_index("ix_notification_org_id", "notification", ["org_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_notification_org_id", table_name="notification", schema=SCHEMA)
    op.drop_index("ix_notification_complaint_id", table_name="notification", schema=SCHEMA)
    op.drop_index("ix_notification_event_id", table_name="notification", schema=SCHEMA)
    op.drop_table("notification", schema=SCHEMA)
