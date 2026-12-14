from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    desc,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, UTCDateTime, utc_now


class SyncRun(Base):
    """Audit log & single-flight lock for manual synchronization runs (BD-04, TQ-11/12/13/16)."""

    __tablename__ = "sync_runs"
    __table_args__ = (
        CheckConstraint("trigger_type IN ('manual')", name="trigger_type_manual"),
        CheckConstraint(
            "execution_status IN ('RUNNING','SUCCESS','SUCCESS_WITH_WARNINGS','FAILED')",
            name="execution_status_valid",
        ),
        CheckConstraint(
            "feed_quality IN ('UNASSESSED','VALID','SUSPICIOUS_COUNT','INVALID')",
            name="feed_quality_valid",
        ),
        CheckConstraint(
            "source_payload_bytes IS NULL OR source_payload_bytes >= 0",
            name="source_payload_bytes_non_negative",
        ),
        CheckConstraint(
            "baseline_unique_count IS NULL OR baseline_unique_count >= 0",
            name="baseline_unique_count_non_negative",
        ),
        CheckConstraint("raw_record_count >= 0", name="raw_record_count_non_negative"),
        CheckConstraint("unique_product_count >= 0", name="unique_product_count_non_negative"),
        CheckConstraint("duplicate_record_count >= 0", name="duplicate_record_count_non_negative"),
        CheckConstraint("new_product_count >= 0", name="new_product_count_non_negative"),
        CheckConstraint("updated_product_count >= 0", name="updated_product_count_non_negative"),
        CheckConstraint("price_change_count >= 0", name="price_change_count_non_negative"),
        CheckConstraint("conflict_count >= 0", name="conflict_count_non_negative"),
        CheckConstraint("missing_product_count >= 0", name="missing_product_count_non_negative"),
        CheckConstraint("warning_count >= 0", name="warning_count_non_negative"),
        CheckConstraint("retention_deleted_count >= 0", name="retention_deleted_non_negative"),
        CheckConstraint(
            "retention_status IN ('NOT_RUN','COMPLETED','FAILED')",
            name="retention_status_valid",
        ),
        Index(
            "uq_sync_runs_one_running",
            "provider_id",
            unique=True,
            sqlite_where=text("execution_status = 'RUNNING'"),
        ),
        Index("ix_sync_runs_provider_started", "provider_id", desc("started_at")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("providers.id", ondelete="RESTRICT"), nullable=False
    )
    trigger_type: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")
    execution_status: Mapped[str] = mapped_column(String(24), nullable=False)
    feed_quality: Mapped[str] = mapped_column(String(24), nullable=False, default="UNASSESSED")
    current_stage: Mapped[str | None] = mapped_column(String(64), nullable=True)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    source_http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_payload_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    baseline_unique_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    raw_record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unique_product_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    new_product_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_product_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    price_change_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conflict_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_product_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    warning_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    retention_deleted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    retention_status: Mapped[str] = mapped_column(String(16), nullable=False, default="NOT_RUN")


class SyncConflict(Base):
    """Unresolved duplicate source record conflict diagnostics (OQ-03, TQ-16)."""

    __tablename__ = "sync_conflicts"
    __table_args__ = (
        CheckConstraint(
            "json_valid(conflicting_values_json)", name="conflicting_values_json_valid"
        ),
        CheckConstraint(
            "resolution_action IN ('preserved_existing','set_unknown','merged_non_conflicting')",
            name="resolution_action_valid",
        ),
        Index("ix_sync_conflicts_run_id", "sync_run_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sync_run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sync_runs.id", ondelete="CASCADE"), nullable=False
    )
    provider_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("providers.id", ondelete="RESTRICT"), nullable=False
    )
    source_product_id: Mapped[str] = mapped_column(String(64), nullable=False)
    product_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    conflict_field: Mapped[str] = mapped_column(String(64), nullable=False)
    conflicting_values_json: Mapped[str] = mapped_column(Text, nullable=False)
    resolution_action: Mapped[str] = mapped_column(String(32), nullable=False)
    resolved_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
