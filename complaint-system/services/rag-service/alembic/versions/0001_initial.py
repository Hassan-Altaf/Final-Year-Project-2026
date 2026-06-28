"""initial rag schema: kb_document, kb_chunk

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

SCHEMA = "rag"
STATUSES = ("PENDING", "INDEXED", "FAILED")


def upgrade() -> None:
    op.create_table(
        "kb_document",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("source_filename", sa.String(length=255), nullable=True),
        sa.Column("content_type", sa.String(length=100), nullable=True),
        sa.Column("char_count", sa.Integer(), nullable=False),
        sa.Column("chunk_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("error", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_kb_document"),
        sa.CheckConstraint("status IN ('" + "','".join(STATUSES) + "')", name="ck_kb_document_status"),
        schema=SCHEMA,
    )
    op.create_index("ix_kb_document_org_id", "kb_document", ["org_id"], schema=SCHEMA)

    op.create_table(
        "kb_chunk",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_kb_chunk"),
        sa.ForeignKeyConstraint(
            ["document_id"],
            [f"{SCHEMA}.kb_document.id"],
            name="fk_kb_chunk_document_id_kb_document",
            ondelete="CASCADE",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_kb_chunk_document_id", "kb_chunk", ["document_id"], schema=SCHEMA)
    op.create_index("ix_kb_chunk_org_id", "kb_chunk", ["org_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_kb_chunk_org_id", table_name="kb_chunk", schema=SCHEMA)
    op.drop_index("ix_kb_chunk_document_id", table_name="kb_chunk", schema=SCHEMA)
    op.drop_table("kb_chunk", schema=SCHEMA)
    op.drop_index("ix_kb_document_org_id", table_name="kb_document", schema=SCHEMA)
    op.drop_table("kb_document", schema=SCHEMA)
