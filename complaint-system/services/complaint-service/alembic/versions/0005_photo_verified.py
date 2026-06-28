"""complaint.photo_verified (AI relevance verdict, FR-12)

Revision ID: 0005_photo_verified
Revises: 0004_team_assignment
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_photo_verified"
down_revision: Union[str, None] = "0004_team_assignment"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "complaint"


def upgrade() -> None:
    op.add_column("complaint", sa.Column("photo_verified", sa.Boolean(), nullable=True), schema=SCHEMA)


def downgrade() -> None:
    op.drop_column("complaint", "photo_verified", schema=SCHEMA)
