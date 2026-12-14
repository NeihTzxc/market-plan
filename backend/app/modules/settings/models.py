from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, UTCDateTime, utc_now


class AppSettings(Base):
    """Singleton personal application preferences table (TQ-15, BLK-01/OQ-13)."""

    __tablename__ = "app_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="singleton_id"),
        CheckConstraint("show_remote_images IN (0, 1)", name="show_remote_images_bool"),
        CheckConstraint(
            "default_catalog_sort IN ('relevance','price_asc','price_desc',"
            "'unit_price_liter_asc','unit_price_kg_asc','unit_price_unit_asc')",
            name="default_catalog_sort_valid",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    default_branch_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("branches.id", ondelete="SET NULL"), nullable=True
    )
    show_remote_images: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    default_catalog_sort: Mapped[str] = mapped_column(
        String(32), nullable=False, default="relevance"
    )
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )
