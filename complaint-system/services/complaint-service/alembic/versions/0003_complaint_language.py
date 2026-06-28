"""complaint.language column (drives bilingual notifications)

Revision ID: 0003_complaint_language
Revises: 0002_sla_and_subscribers
Create Date: 2026-06-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_complaint_language"
down_revision: Union[str, None] = "0002_sla_and_subscribers"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "complaint"


def upgrade() -> None:
    op.add_column(
        "complaint",
        sa.Column("language", sa.String(length=5), server_default="en", nullable=False),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_column("complaint", "language", schema=SCHEMA)
