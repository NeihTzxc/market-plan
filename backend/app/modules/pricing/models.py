from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    desc,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, UTCDateTime, utc_now


class ProductPriceHistory(Base):
    """Observed reference price events with 12-calendar-month retention (BD-05, OQ-06, TQ-02/03)."""

    __tablename__ = "product_price_history"
    __table_args__ = (
        CheckConstraint("event_type IN ('initial','change')", name="event_type_valid"),
        CheckConstraint("price_vnd >= 0", name="price_vnd_non_negative"),
        CheckConstraint(
            "previous_price_vnd IS NULL OR previous_price_vnd >= 0",
            name="previous_price_non_negative",
        ),
        CheckConstraint(
            "(event_type = 'initial' AND previous_price_vnd IS NULL) OR "
            "(event_type = 'change' AND previous_price_vnd IS NOT NULL "
            "AND price_vnd != previous_price_vnd)",
            name="event_type_previous_price_consistent",
        ),
        Index("ix_price_history_product_obs", "product_id", desc("observed_at")),
        Index("ix_price_history_observed_at", "observed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False
    )
    sync_run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sync_runs.id", ondelete="RESTRICT"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(16), nullable=False)
    price_vnd: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_price_vnd: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_store_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    observed_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)


class ManualBranchPrice(Base):
    """User-entered manual branch-specific price override (BD-01, OQ-05)."""

    __tablename__ = "manual_branch_prices"
    __table_args__ = (
        UniqueConstraint("product_id", "branch_id", name="uq_manual_prices_product_branch"),
        CheckConstraint("price_vnd >= 0", name="price_vnd_non_negative"),
        CheckConstraint("note IS NULL OR length(note) <= 200", name="note_max_length"),
        Index("ix_manual_prices_branch_product", "branch_id", "product_id", "price_vnd"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False
    )
    branch_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False
    )
    price_vnd: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    observed_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )
