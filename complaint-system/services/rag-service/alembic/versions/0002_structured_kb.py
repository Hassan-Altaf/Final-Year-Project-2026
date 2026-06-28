"""structured KB: kb_chunk +complaint_type/+field_schema, add kb_audit_log

Revision ID: 0002_structured_kb
Revises: 0001_initial
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_structured_kb"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "rag"
AUDIT_ACTIONS = ("UPLOAD", "DELETE", "REINDEX")


def upgrade() -> None:
    op.add_column(
        "kb_chunk", sa.Column("complaint_type", sa.String(length=50), nullable=True), schema=SCHEMA
    )
    op.add_column(
        "kb_chunk",
        sa.Column("field_schema", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        schema=SCHEMA,
    )
    op.create_index("ix_kb_chunk_complaint_type", "kb_chunk", ["complaint_type"], schema=SCHEMA)

    op.create_table(
        "kb_audit_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=True),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("actor_role", sa.String(length=20), nullable=True),
        sa.Column("detail", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_kb_audit_log"),
        sa.CheckConstraint(
            "action IN ('" + "','".join(AUDIT_ACTIONS) + "')", name="ck_kb_audit_log_action"
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_kb_audit_log_org_id", "kb_audit_log", ["org_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_kb_audit_log_org_id", table_name="kb_audit_log", schema=SCHEMA)
    op.drop_table("kb_audit_log", schema=SCHEMA)
    op.drop_index("ix_kb_chunk_complaint_type", table_name="kb_chunk", schema=SCHEMA)
    op.drop_column("kb_chunk", "field_schema", schema=SCHEMA)
    op.drop_column("kb_chunk", "complaint_type", schema=SCHEMA)
