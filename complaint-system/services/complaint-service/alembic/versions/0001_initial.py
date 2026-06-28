"""initial complaint schema: citizen, complaint, status_history, complaint_counter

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

SCHEMA = "complaint"
STATUSES = ("Submitted", "Assigned", "In Progress", "Resolved", "Closed", "Escalated")
PRIORITIES = ("Low", "Medium", "High", "Critical")


def upgrade() -> None:
    op.create_table(
        "citizen",
        sa.Column("citizen_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("citizen_id", name="pk_citizen"),
        sa.UniqueConstraint("phone", name="uq_citizen_phone"),
        schema=SCHEMA,
    )

    op.create_table(
        "complaint",
        sa.Column("complaint_id", sa.String(length=20), nullable=False),
        sa.Column("citizen_id", sa.Integer(), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("type_label", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=False),
        sa.Column("emergency", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("latitude", sa.Numeric(precision=10, scale=8), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=11, scale=8), nullable=True),
        sa.Column("location_method", sa.String(length=10), nullable=True),
        sa.Column("location_address", sa.Text(), nullable=True),
        sa.Column("photo_path", sa.String(length=255), nullable=True),
        sa.Column("cluster_flag", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("fields", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("pdf_path", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("complaint_id", name="pk_complaint"),
        sa.CheckConstraint("status IN ('" + "','".join(STATUSES) + "')", name="ck_complaint_status_valid"),
        sa.CheckConstraint("priority IN ('" + "','".join(PRIORITIES) + "')", name="ck_complaint_priority_valid"),
        sa.ForeignKeyConstraint(
            ["citizen_id"], [f"{SCHEMA}.citizen.citizen_id"],
            name="fk_complaint_citizen_id_citizen", ondelete="RESTRICT",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_complaint_citizen_id", "complaint", ["citizen_id"], schema=SCHEMA)
    op.create_index("ix_complaint_org_id", "complaint", ["org_id"], schema=SCHEMA)

    op.create_table(
        "status_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("complaint_id", sa.String(length=20), nullable=False),
        sa.Column("from_status", sa.String(length=20), nullable=True),
        sa.Column("to_status", sa.String(length=20), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("changed_by", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_status_history"),
        sa.ForeignKeyConstraint(
            ["complaint_id"], [f"{SCHEMA}.complaint.complaint_id"],
            name="fk_status_history_complaint_id_complaint", ondelete="CASCADE",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_status_history_complaint_id", "status_history", ["complaint_id"], schema=SCHEMA)

    op.create_table(
        "complaint_counter",
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("last_seq", sa.Integer(), server_default="0", nullable=False),
        sa.PrimaryKeyConstraint("org_id", "year", name="pk_complaint_counter"),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_table("complaint_counter", schema=SCHEMA)
    op.drop_index("ix_status_history_complaint_id", table_name="status_history", schema=SCHEMA)
    op.drop_table("status_history", schema=SCHEMA)
    op.drop_index("ix_complaint_org_id", table_name="complaint", schema=SCHEMA)
    op.drop_index("ix_complaint_citizen_id", table_name="complaint", schema=SCHEMA)
    op.drop_table("complaint", schema=SCHEMA)
    op.drop_table("citizen", schema=SCHEMA)
