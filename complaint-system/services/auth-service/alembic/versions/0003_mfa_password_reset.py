"""mfa fields + password reset tokens

Revision ID: 0003_mfa_password_reset
Revises: 0002_admin_audit
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_mfa_password_reset"
down_revision: Union[str, None] = "0002_admin_audit"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "auth"


def upgrade() -> None:
    op.add_column("users", sa.Column("mfa_secret", sa.String(length=32), nullable=True), schema=SCHEMA)
    op.add_column(
        "users",
        sa.Column("mfa_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        schema=SCHEMA,
    )
    op.create_table(
        "password_reset_token",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
        sa.ForeignKeyConstraint(["user_id"], [f"{SCHEMA}.users.id"], ondelete="CASCADE"),
        schema=SCHEMA,
    )
    op.create_index("ix_password_reset_user_id", "password_reset_token", ["user_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_index("ix_password_reset_user_id", table_name="password_reset_token", schema=SCHEMA)
    op.drop_table("password_reset_token", schema=SCHEMA)
    op.drop_column("users", "mfa_enabled", schema=SCHEMA)
    op.drop_column("users", "mfa_secret", schema=SCHEMA)
