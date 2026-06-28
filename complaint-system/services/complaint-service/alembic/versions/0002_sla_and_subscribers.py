"""SLA deadline columns + subscriber table

Revision ID: 0002_sla_and_subscribers
Revises: 0001_initial
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_sla_and_subscribers"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "complaint"


def upgrade() -> None:
    op.add_column(
        "complaint",
        sa.Column("response_due_at", sa.DateTime(timezone=True), nullable=True),
        schema=SCHEMA,
    )
    op.add_column(
        "complaint",
        sa.Column("resolution_due_at", sa.DateTime(timezone=True), nullable=True),
        schema=SCHEMA,
    )

    op.create_table(
        "subscriber",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("complaint_id", sa.String(length=20), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_subscriber"),
        sa.UniqueConstraint("complaint_id", "phone", name="uq_subscriber_complaint_id"),
        sa.ForeignKeyConstraint(
            ["complaint_id"], [f"{SCHEMA}.complaint.complaint_id"],
            name="fk_subscriber_complaint_id_complaint", ondelete="CASCADE",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_subscriber_complaint_id", "subscriber", ["complaint_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_subscriber_complaint_id", table_name="subscriber", schema=SCHEMA)
    op.drop_table("subscriber", schema=SCHEMA)
    op.drop_column("complaint", "resolution_due_at", schema=SCHEMA)
    op.drop_column("complaint", "response_due_at", schema=SCHEMA)
