from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UTCDateTime, utc_now


class Category(Base):
    """Self-referencing internal Vietnamese grocery taxonomy (BD-03, OQ-01)."""

    __tablename__ = "categories"
    __table_args__ = (
        CheckConstraint("sort_order >= 0", name="sort_order_non_negative"),
        CheckConstraint("is_active IN (0, 1)", name="is_active_bool"),
        CheckConstraint("is_system_fallback IN (0, 1)", name="is_system_fallback_bool"),
        CheckConstraint("parent_id IS NULL OR parent_id != id", name="no_self_parent"),
        Index("ix_categories_parent_sort", "parent_id", "sort_order"),
        Index(
            "uq_categories_single_fallback",
            "is_system_fallback",
            unique=True,
            sqlite_where=text("is_system_fallback = 1"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=True
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_system_fallback: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )

    parent: Mapped["Category | None"] = relationship(remote_side="Category.id")


class SourceCategoryMapping(Base):
    """Default mapping from provider source category keys to internal categories (FR-04-02)."""

    __tablename__ = "source_category_mappings"
    __table_args__ = (
        UniqueConstraint(
            "provider_id", "source_category_key", name="uq_source_cat_map_provider_key"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("providers.id", ondelete="RESTRICT"), nullable=False
    )
    source_category_key: Mapped[str] = mapped_column(String(120), nullable=False)
    source_category_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )
