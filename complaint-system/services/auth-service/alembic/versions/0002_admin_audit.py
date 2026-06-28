"""admin-action audit log (FR-30)

Revision ID: 0002_admin_audit
Revises: 0001_initial
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_admin_audit"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "auth"


def upgrade() -> None:
    op.create_table(
        "admin_audit_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("actor_role", sa.String(length=20), nullable=True),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("target_type", sa.String(length=20), nullable=True),
        sa.Column("target_id", sa.String(length=50), nullable=True),
        sa.Column("org_id", sa.Integer(), nullable=True),
        sa.Column("detail", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_admin_audit_log"),
        schema=SCHEMA,
    )
    op.create_index("ix_admin_audit_log_action", "admin_audit_log", ["action"], schema=SCHEMA)
    op.create_index("ix_admin_audit_log_org_id", "admin_audit_log", ["org_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_admin_audit_log_org_id", table_name="admin_audit_log", schema=SCHEMA)
    op.drop_index("ix_admin_audit_log_action", table_name="admin_audit_log", schema=SCHEMA)
    op.drop_table("admin_audit_log", schema=SCHEMA)
