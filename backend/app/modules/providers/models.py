from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UTCDateTime, utc_now


class Provider(Base):
    """Registered supermarket data provider (GO! Vietnam in V1.0; extensible per BD-07)."""

    __tablename__ = "providers"
    __table_args__ = (CheckConstraint("is_active IN (0, 1)", name="is_active_bool"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    base_url: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )

    branches: Mapped[list["Branch"]] = relationship(back_populates="provider")


class Branch(Base):
    """Physical supermarket branch scoped to a provider."""

    __tablename__ = "branches"
    __table_args__ = (
        UniqueConstraint("provider_id", "source_branch_id", name="uq_branches_provider_source"),
        CheckConstraint("is_active IN (0, 1)", name="is_active_bool"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("providers.id", ondelete="RESTRICT"), nullable=False
    )
    source_branch_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source_site_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    region_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    business_unit_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    open_time: Mapped[str | None] = mapped_column(String(16), nullable=True)
    close_time: Mapped[str | None] = mapped_column(String(16), nullable=True)
    latitude: Mapped[str | None] = mapped_column(String(32), nullable=True)
    longitude: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )

    provider: Mapped["Provider"] = relationship(back_populates="branches")
