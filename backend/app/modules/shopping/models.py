from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    desc,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UTCDateTime, utc_now


class ShoppingList(Base):
    """Personal shopping list scoped to one intended branch (BD-06, OQ-09, TQ-09)."""

    __tablename__ = "shopping_lists"
    __table_args__ = (
        CheckConstraint("length(trim(name)) BETWEEN 1 AND 120", name="name_length_valid"),
        CheckConstraint("status IN ('DRAFT','SHOPPING','COMPLETED')", name="status_valid"),
        CheckConstraint(
            "status != 'COMPLETED' OR completed_at IS NOT NULL",
            name="completed_at_required",
        ),
        Index("ix_shopping_lists_status_updated", "status", desc("updated_at")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    branch_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="DRAFT")
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )

    items: Mapped[list["ShoppingListItem"]] = relationship(
        back_populates="shopping_list", cascade="all, delete-orphan"
    )


class ShoppingListItem(Base):
    """Catalog or manual item with fixed-point quantity_scaled (scale=1000) & price snapshot."""

    __tablename__ = "shopping_list_items"
    __table_args__ = (
        CheckConstraint("item_type IN ('catalog','manual')", name="item_type_valid"),
        CheckConstraint(
            "length(trim(name_snapshot)) BETWEEN 1 AND 255",
            name="name_snapshot_length_valid",
        ),
        CheckConstraint("quantity_mode IN ('packaged','weight')", name="quantity_mode_valid"),
        CheckConstraint(
            "quantity_scaled > 0 AND quantity_scaled <= 100000000",
            name="quantity_scaled_range",
        ),
        CheckConstraint(
            "estimated_unit_price_vnd IS NULL OR estimated_unit_price_vnd >= 0",
            name="estimated_unit_price_non_negative",
        ),
        CheckConstraint(
            "price_source IN ('manual_branch','reference','manual_item','unknown')",
            name="price_source_valid",
        ),
        CheckConstraint("is_price_manually_edited IN (0, 1)", name="is_price_manually_edited_bool"),
        CheckConstraint("is_collected IN (0, 1)", name="is_collected_bool"),
        CheckConstraint("sort_order >= 0", name="sort_order_non_negative"),
        CheckConstraint(
            "(item_type = 'catalog' AND product_id IS NOT NULL) OR "
            "(item_type = 'manual' AND product_id IS NULL)",
            name="item_type_product_id_consistent",
        ),
        CheckConstraint(
            "quantity_mode != 'packaged' OR quantity_scaled % 1000 = 0",
            name="packaged_whole_units",
        ),
        CheckConstraint(
            "(estimated_unit_price_vnd IS NULL AND price_source = 'unknown') OR "
            "(estimated_unit_price_vnd IS NOT NULL AND price_source != 'unknown')",
            name="price_and_source_consistent",
        ),
        Index(
            "uq_shopping_list_items_list_product",
            "shopping_list_id",
            "product_id",
            unique=True,
            sqlite_where=text("product_id IS NOT NULL"),
        ),
        Index("ix_shopping_list_items_list_sort", "shopping_list_id", "sort_order", "id"),
        Index(
            "ix_shopping_list_items_product",
            "product_id",
            sqlite_where=text("product_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shopping_list_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("shopping_lists.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=True
    )
    item_type: Mapped[str] = mapped_column(String(16), nullable=False)
    name_snapshot: Mapped[str] = mapped_column(String(255), nullable=False)
    selling_unit_snapshot: Mapped[str | None] = mapped_column(String(32), nullable=True)
    packaging_snapshot: Mapped[str | None] = mapped_column(String(120), nullable=True)
    quantity_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="packaged")
    quantity_scaled: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_unit_price_vnd: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price_source: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown")
    is_price_manually_edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_collected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )

    shopping_list: Mapped["ShoppingList"] = relationship(back_populates="items")
