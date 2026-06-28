"""field-team assignment: complaint columns + team_assignment table (FR-24)

Revision ID: 0004_team_assignment
Revises: 0003_complaint_language
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_team_assignment"
down_revision: Union[str, None] = "0003_complaint_language"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "complaint"


def upgrade() -> None:
    op.add_column("complaint", sa.Column("assigned_team_id", sa.Integer(), nullable=True), schema=SCHEMA)
    op.add_column("complaint", sa.Column("assigned_team_name", sa.String(length=100), nullable=True), schema=SCHEMA)

    op.create_table(
        "team_assignment",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("complaint_id", sa.String(length=20), nullable=False),
        sa.Column("team_id", sa.Integer(), nullable=False),
        sa.Column("team_name", sa.String(length=100), nullable=True),
        sa.Column("assigned_by", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_team_assignment"),
        sa.ForeignKeyConstraint(
            ["complaint_id"], [f"{SCHEMA}.complaint.complaint_id"],
            name="fk_team_assignment_complaint_id_complaint", ondelete="CASCADE",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_team_assignment_complaint_id", "team_assignment", ["complaint_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_team_assignment_complaint_id", table_name="team_assignment", schema=SCHEMA)
    op.drop_table("team_assignment", schema=SCHEMA)
    op.drop_column("complaint", "assigned_team_name", schema=SCHEMA)
    op.drop_column("complaint", "assigned_team_id", schema=SCHEMA)
