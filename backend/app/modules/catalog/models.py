from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, UTCDateTime, utc_now


class Product(Base):
    """Provider-scoped product catalog with Minimal Hybrid attributes (TQ-01, TQ-07, OQ-02)."""

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("provider_id", "source_product_id", name="uq_products_provider_source"),
        CheckConstraint(
            "package_type IN ("
            "'carton','pack','box','pouch','bottle','can','jar','bag','cup','unknown'"
            ")",
            name="package_type_valid",
        ),
        CheckConstraint(
            "package_quantity IS NULL OR package_quantity > 0",
            name="package_quantity_positive",
        ),
        CheckConstraint(
            "measurement_dimension IN ('volume','weight','count','unknown')",
            name="measurement_dimension_valid",
        ),
        CheckConstraint(
            "unit_volume_ml IS NULL OR unit_volume_ml > 0", name="unit_volume_positive"
        ),
        CheckConstraint("unit_weight_g IS NULL OR unit_weight_g > 0", name="unit_weight_positive"),
        CheckConstraint(
            "total_volume_ml IS NULL OR total_volume_ml > 0", name="total_volume_positive"
        ),
        CheckConstraint(
            "total_weight_g IS NULL OR total_weight_g > 0", name="total_weight_positive"
        ),
        CheckConstraint(
            "sugar_level IN ('no_sugar','low_sugar','sweetened','unsweetened_pure','unknown')",
            name="sugar_level_valid",
        ),
        CheckConstraint(
            "flavor IN ('plain','chocolate','strawberry','vanilla','fruit_other','unknown')",
            name="flavor_valid",
        ),
        CheckConstraint(
            "milk_processing IN ('uht','pasteurized','organic','unknown')",
            name="milk_processing_valid",
        ),
        CheckConstraint(
            "extra_attributes_json IS NULL OR json_valid(extra_attributes_json)",
            name="extra_attributes_json_valid",
        ),
        CheckConstraint(
            "normalization_confidence IN ('high','ambiguous','unknown')",
            name="normalization_confidence_valid",
        ),
        CheckConstraint(
            "reference_price_vnd IS NULL OR reference_price_vnd >= 0",
            name="reference_price_non_negative",
        ),
        CheckConstraint(
            "reference_price_scope IN ('provider_default_feed','branch_verified','unknown')",
            name="reference_price_scope_valid",
        ),
        CheckConstraint(
            "reference_availability IN ('in_stock','out_of_stock','unknown')",
            name="reference_availability_valid",
        ),
        CheckConstraint(
            "lifecycle_status IN ('ACTIVE','INACTIVE')",
            name="lifecycle_status_valid",
        ),
        CheckConstraint(
            "effective_category_id IS NOT NULL "
            "AND auto_category_id IS NOT NULL "
            "AND effective_category_id = COALESCE(manual_category_id, auto_category_id)",
            name="effective_category_consistent",
        ),
        Index(
            "ix_products_barcode",
            "barcode",
            sqlite_where=text("barcode IS NOT NULL"),
        ),
        Index(
            "ix_products_effective_cat_pkg",
            "effective_category_id",
            "package_type",
            "lifecycle_status",
        ),
        Index(
            "ix_products_brand_norm",
            "brand_normalized",
            sqlite_where=text("brand_normalized IS NOT NULL"),
        ),
        Index(
            "ix_products_ref_price",
            "reference_price_vnd",
            sqlite_where=text("reference_price_vnd IS NOT NULL"),
        ),
        Index(
            "ix_products_lifecycle_last_seen",
            "provider_id",
            "lifecycle_status",
            "last_seen_at",
        ),
        Index("ix_products_auto_category", "auto_category_id"),
        Index(
            "ix_products_manual_category",
            "manual_category_id",
            sqlite_where=text("manual_category_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("providers.id", ondelete="RESTRICT"), nullable=False
    )
    source_product_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source_name: Mapped[str] = mapped_column(String(500), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(500), nullable=False)
    brand_raw: Mapped[str | None] = mapped_column(String(160), nullable=True)
    brand_normalized: Mapped[str | None] = mapped_column(String(120), nullable=True)
    barcode: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_category_raw: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    auto_category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    manual_category_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=True
    )
    effective_category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )

    package_type: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    package_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    selling_unit: Mapped[str] = mapped_column(String(32), nullable=False, default="unit")
    measurement_dimension: Mapped[str] = mapped_column(
        String(16), nullable=False, default="unknown"
    )
    unit_volume_ml: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit_weight_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_volume_ml: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_weight_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    sugar_level: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    flavor: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    milk_processing: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    extra_attributes_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    normalization_confidence: Mapped[str] = mapped_column(
        String(16), nullable=False, default="unknown"
    )
    normalization_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1.0")

    reference_price_vnd: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reference_price_scope: Mapped[str] = mapped_column(
        String(32), nullable=False, default="provider_default_feed"
    )
    reference_store_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reference_availability: Mapped[str] = mapped_column(
        String(16), nullable=False, default="unknown"
    )
    price_observed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    price_changed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    lifecycle_status: Mapped[str] = mapped_column(String(16), nullable=False, default="ACTIVE")

    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )
