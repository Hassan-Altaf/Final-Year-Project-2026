"""initial geo schema: cluster_alert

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

SCHEMA = "geo"


def upgrade() -> None:
    op.create_table(
        "cluster_alert",
        sa.Column("cluster_id", sa.Integer(), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("center_lat", sa.Numeric(precision=10, scale=8), nullable=False),
        sa.Column("center_lng", sa.Numeric(precision=11, scale=8), nullable=False),
        sa.Column("radius_m", sa.Integer(), server_default="500", nullable=False),
        sa.Column("complaint_count", sa.Integer(), nullable=False),
        sa.Column("complaint_ids", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("cluster_id", name="pk_cluster_alert"),
        sa.CheckConstraint("complaint_count >= 3", name="ck_cluster_alert_complaint_count_min"),
        schema=SCHEMA,
    )
    op.create_index("ix_cluster_alert_org_id", "cluster_alert", ["org_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_cluster_alert_org_id", table_name="cluster_alert", schema=SCHEMA)
    op.drop_table("cluster_alert", schema=SCHEMA)
