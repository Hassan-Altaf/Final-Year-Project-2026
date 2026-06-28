"""resolution feedback (FR-27) + resolved_at + pdf access_token

Revision ID: 0006_feedback_analytics_pdf
Revises: 0005_photo_verified
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_feedback_analytics_pdf"
down_revision: Union[str, None] = "0005_photo_verified"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "complaint"


def upgrade() -> None:
    op.add_column("complaint", sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True), schema=SCHEMA)
    op.add_column("complaint", sa.Column("access_token", sa.String(length=64), nullable=True), schema=SCHEMA)
    # Backfill a random token for any existing complaint so its PDF isn't reachable by id alone.
    op.execute(
        f"UPDATE {SCHEMA}.complaint SET access_token = md5(random()::text || complaint_id) "
        "WHERE access_token IS NULL"
    )

    op.create_table(
        "feedback",
        sa.Column("feedback_id", sa.Integer(), nullable=False),
        sa.Column("complaint_id", sa.String(length=20), nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("comments", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("feedback_id", name="pk_feedback"),
        sa.CheckConstraint("rating >= 1 AND rating <= 5", name="ck_feedback_rating_range"),
        sa.UniqueConstraint("complaint_id", name="uq_feedback_complaint_id"),
        sa.ForeignKeyConstraint(
            ["complaint_id"], [f"{SCHEMA}.complaint.complaint_id"],
            name="fk_feedback_complaint_id_complaint", ondelete="CASCADE",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_feedback_complaint_id", "feedback", ["complaint_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_feedback_complaint_id", table_name="feedback", schema=SCHEMA)
    op.drop_table("feedback", schema=SCHEMA)
    op.drop_column("complaint", "access_token", schema=SCHEMA)
    op.drop_column("complaint", "resolved_at", schema=SCHEMA)
