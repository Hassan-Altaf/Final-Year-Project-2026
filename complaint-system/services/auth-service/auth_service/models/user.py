from __future__ import annotations

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.roles import ALL_ROLES
from .base import Base, TimestampMixin
from .organization import Organization


class User(Base, TimestampMixin):
    # 'users' (not 'user' — reserved word in PostgreSQL).
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('" + "','".join(ALL_ROLES) + "')",
            name="role_valid",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    org_id: Mapped[int | None] = mapped_column(
        ForeignKey("auth.organization.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    mfa_secret: Mapped[str | None] = mapped_column(String(32), nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    organization: Mapped[Organization | None] = relationship(lazy="joined")
