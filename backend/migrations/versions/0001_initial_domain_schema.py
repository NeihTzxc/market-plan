"""Initial domain schema: 12 relational tables, constraints, and indexes.

Revision ID: 0001_initial_domain_schema
Revises:
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_domain_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. providers
    op.create_table(
        "providers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("base_url", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint("is_active IN (0, 1)", name="ck_providers_is_active_bool"),
        sa.PrimaryKeyConstraint("id", name="pk_providers"),
        sa.UniqueConstraint("code", name="uq_providers_code"),
    )

    # 2. categories
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("is_system_fallback", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint("sort_order >= 0", name="ck_categories_sort_order_non_negative"),
        sa.CheckConstraint("is_active IN (0, 1)", name="ck_categories_is_active_bool"),
        sa.CheckConstraint(
            "is_system_fallback IN (0, 1)", name="ck_categories_is_system_fallback_bool"
        ),
        sa.CheckConstraint("parent_id IS NULL OR parent_id != id", name="ck_categories_no_self_parent"),
        sa.ForeignKeyConstraint(
            ["parent_id"], ["categories.id"], name="fk_categories_parent_id_categories", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_categories"),
        sa.UniqueConstraint("code", name="uq_categories_code"),
        sa.UniqueConstraint("slug", name="uq_categories_slug"),
    )
    op.create_index("ix_categories_parent_sort", "categories", ["parent_id", "sort_order"])
    op.create_index(
        "uq_categories_single_fallback",
        "categories",
        ["is_system_fallback"],
        unique=True,
        sqlite_where=sa.text("is_system_fallback = 1"),
    )

    # 3. branches
    op.create_table(
        "branches",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("source_branch_id", sa.String(length=64), nullable=False),
        sa.Column("source_site_code", sa.String(length=64), nullable=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("region_code", sa.String(length=32), nullable=True),
        sa.Column("business_unit_code", sa.String(length=32), nullable=True),
        sa.Column("open_time", sa.String(length=16), nullable=True),
        sa.Column("close_time", sa.String(length=16), nullable=True),
        sa.Column("latitude", sa.String(length=32), nullable=True),
        sa.Column("longitude", sa.String(length=32), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("last_seen_at", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint("is_active IN (0, 1)", name="ck_branches_is_active_bool"),
        sa.ForeignKeyConstraint(
            ["provider_id"], ["providers.id"], name="fk_branches_provider_id_providers", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_branches"),
        sa.UniqueConstraint("provider_id", "source_branch_id", name="uq_branches_provider_source"),
    )

    # 4. source_category_mappings
    op.create_table(
        "source_category_mappings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("source_category_key", sa.String(length=120), nullable=False),
        sa.Column("source_category_name", sa.String(length=160), nullable=True),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(
            ["provider_id"],
            ["providers.id"],
            name="fk_source_category_mappings_provider_id_providers",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name="fk_source_category_mappings_category_id_categories",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_source_category_mappings"),
        sa.UniqueConstraint(
            "provider_id", "source_category_key", name="uq_source_cat_map_provider_key"
        ),
    )

    # 5. sync_runs
    op.create_table(
        "sync_runs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("trigger_type", sa.String(length=16), nullable=False, server_default=sa.text("'manual'")),
        sa.Column("execution_status", sa.String(length=24), nullable=False),
        sa.Column("feed_quality", sa.String(length=24), nullable=False, server_default=sa.text("'UNASSESSED'")),
        sa.Column("current_stage", sa.String(length=64), nullable=True),
        sa.Column("started_at", sa.String(length=32), nullable=False),
        sa.Column("completed_at", sa.String(length=32), nullable=True),
        sa.Column("source_http_status", sa.Integer(), nullable=True),
        sa.Column("source_payload_bytes", sa.Integer(), nullable=True),
        sa.Column("baseline_unique_count", sa.Integer(), nullable=True),
        sa.Column("raw_record_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("unique_product_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("duplicate_record_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("new_product_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("updated_product_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("price_change_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("conflict_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("missing_product_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("warning_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("retention_deleted_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("retention_status", sa.String(length=16), nullable=False, server_default=sa.text("'NOT_RUN'")),
        sa.CheckConstraint("trigger_type IN ('manual')", name="ck_sync_runs_trigger_type_manual"),
        sa.CheckConstraint(
            "execution_status IN ('RUNNING','SUCCESS','SUCCESS_WITH_WARNINGS','FAILED')",
            name="ck_sync_runs_execution_status_valid",
        ),
        sa.CheckConstraint(
            "feed_quality IN ('UNASSESSED','VALID','SUSPICIOUS_COUNT','INVALID')",
            name="ck_sync_runs_feed_quality_valid",
        ),
        sa.CheckConstraint(
            "source_payload_bytes IS NULL OR source_payload_bytes >= 0",
            name="ck_sync_runs_source_payload_bytes_non_negative",
        ),
        sa.CheckConstraint(
            "baseline_unique_count IS NULL OR baseline_unique_count >= 0",
            name="ck_sync_runs_baseline_unique_count_non_negative",
        ),
        sa.CheckConstraint("raw_record_count >= 0", name="ck_sync_runs_raw_record_count_non_negative"),
        sa.CheckConstraint(
            "unique_product_count >= 0", name="ck_sync_runs_unique_product_count_non_negative"
        ),
        sa.CheckConstraint(
            "duplicate_record_count >= 0", name="ck_sync_runs_duplicate_record_count_non_negative"
        ),
        sa.CheckConstraint("new_product_count >= 0", name="ck_sync_runs_new_product_count_non_negative"),
        sa.CheckConstraint(
            "updated_product_count >= 0", name="ck_sync_runs_updated_product_count_non_negative"
        ),
        sa.CheckConstraint(
            "price_change_count >= 0", name="ck_sync_runs_price_change_count_non_negative"
        ),
        sa.CheckConstraint("conflict_count >= 0", name="ck_sync_runs_conflict_count_non_negative"),
        sa.CheckConstraint(
            "missing_product_count >= 0", name="ck_sync_runs_missing_product_count_non_negative"
        ),
        sa.CheckConstraint("warning_count >= 0", name="ck_sync_runs_warning_count_non_negative"),
        sa.CheckConstraint(
            "retention_deleted_count >= 0", name="ck_sync_runs_retention_deleted_non_negative"
        ),
        sa.CheckConstraint(
            "retention_status IN ('NOT_RUN','COMPLETED','FAILED')",
            name="ck_sync_runs_retention_status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["provider_id"], ["providers.id"], name="fk_sync_runs_provider_id_providers", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_sync_runs"),
    )
    op.create_index(
        "uq_sync_runs_one_running",
        "sync_runs",
        ["provider_id"],
        unique=True,
        sqlite_where=sa.text("execution_status = 'RUNNING'"),
    )
    op.create_index(
        "ix_sync_runs_provider_started",
        "sync_runs",
        ["provider_id", sa.text("started_at DESC")],
    )

    # 6. app_settings (singleton)
    op.create_table(
        "app_settings",
        sa.Column("id", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("default_branch_id", sa.Integer(), nullable=True),
        sa.Column("show_remote_images", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "default_catalog_sort",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'relevance'"),
        ),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_app_settings_singleton_id"),
        sa.CheckConstraint("show_remote_images IN (0, 1)", name="ck_app_settings_show_remote_images_bool"),
        sa.CheckConstraint(
            "default_catalog_sort IN ('relevance','price_asc','price_desc',"
            "'unit_price_liter_asc','unit_price_kg_asc','unit_price_unit_asc')",
            name="ck_app_settings_default_catalog_sort_valid",
        ),
        sa.ForeignKeyConstraint(
            ["default_branch_id"],
            ["branches.id"],
            name="fk_app_settings_default_branch_id_branches",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_app_settings"),
    )

    # 7. products
    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("source_product_id", sa.String(length=64), nullable=False),
        sa.Column("source_name", sa.String(length=500), nullable=False),
        sa.Column("normalized_name", sa.String(length=500), nullable=False),
        sa.Column("brand_raw", sa.String(length=160), nullable=True),
        sa.Column("brand_normalized", sa.String(length=120), nullable=True),
        sa.Column("barcode", sa.String(length=64), nullable=True),
        sa.Column("source_category_raw", sa.String(length=120), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("source_image_url", sa.String(length=500), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("auto_category_id", sa.Integer(), nullable=False),
        sa.Column("manual_category_id", sa.Integer(), nullable=True),
        sa.Column("effective_category_id", sa.Integer(), nullable=False),
        sa.Column("package_type", sa.String(length=32), nullable=False, server_default=sa.text("'unknown'")),
        sa.Column("package_quantity", sa.Integer(), nullable=True),
        sa.Column("selling_unit", sa.String(length=32), nullable=False, server_default=sa.text("'unit'")),
        sa.Column(
            "measurement_dimension", sa.String(length=16), nullable=False, server_default=sa.text("'unknown'")
        ),
        sa.Column("unit_volume_ml", sa.Float(), nullable=True),
        sa.Column("unit_weight_g", sa.Float(), nullable=True),
        sa.Column("total_volume_ml", sa.Float(), nullable=True),
        sa.Column("total_weight_g", sa.Float(), nullable=True),
        sa.Column("sugar_level", sa.String(length=32), nullable=False, server_default=sa.text("'unknown'")),
        sa.Column("flavor", sa.String(length=32), nullable=False, server_default=sa.text("'unknown'")),
        sa.Column("milk_processing", sa.String(length=32), nullable=False, server_default=sa.text("'unknown'")),
        sa.Column("extra_attributes_json", sa.Text(), nullable=True),
        sa.Column(
            "normalization_confidence",
            sa.String(length=16),
            nullable=False,
            server_default=sa.text("'unknown'"),
        ),
        sa.Column("normalization_version", sa.String(length=16), nullable=False, server_default=sa.text("'1.0'")),
        sa.Column("reference_price_vnd", sa.Integer(), nullable=True),
        sa.Column(
            "reference_price_scope",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'provider_default_feed'"),
        ),
        sa.Column("reference_store_code", sa.String(length=64), nullable=True),
        sa.Column(
            "reference_availability",
            sa.String(length=16),
            nullable=False,
            server_default=sa.text("'unknown'"),
        ),
        sa.Column("price_observed_at", sa.String(length=32), nullable=True),
        sa.Column("price_changed_at", sa.String(length=32), nullable=True),
        sa.Column("first_seen_at", sa.String(length=32), nullable=False),
        sa.Column("last_seen_at", sa.String(length=32), nullable=False),
        sa.Column("lifecycle_status", sa.String(length=16), nullable=False, server_default=sa.text("'ACTIVE'")),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "package_type IN ('carton','pack','box','pouch','bottle','can','jar','bag','cup','unknown')",
            name="ck_products_package_type_valid",
        ),
        sa.CheckConstraint(
            "package_quantity IS NULL OR package_quantity > 0",
            name="ck_products_package_quantity_positive",
        ),
        sa.CheckConstraint(
            "measurement_dimension IN ('volume','weight','count','unknown')",
            name="ck_products_measurement_dimension_valid",
        ),
        sa.CheckConstraint(
            "unit_volume_ml IS NULL OR unit_volume_ml > 0", name="ck_products_unit_volume_positive"
        ),
        sa.CheckConstraint(
            "unit_weight_g IS NULL OR unit_weight_g > 0", name="ck_products_unit_weight_positive"
        ),
        sa.CheckConstraint(
            "total_volume_ml IS NULL OR total_volume_ml > 0", name="ck_products_total_volume_positive"
        ),
        sa.CheckConstraint(
            "total_weight_g IS NULL OR total_weight_g > 0", name="ck_products_total_weight_positive"
        ),
        sa.CheckConstraint(
            "sugar_level IN ('no_sugar','low_sugar','sweetened','unsweetened_pure','unknown')",
            name="ck_products_sugar_level_valid",
        ),
        sa.CheckConstraint(
            "flavor IN ('plain','chocolate','strawberry','vanilla','fruit_other','unknown')",
            name="ck_products_flavor_valid",
        ),
        sa.CheckConstraint(
            "milk_processing IN ('uht','pasteurized','organic','unknown')",
            name="ck_products_milk_processing_valid",
        ),
        sa.CheckConstraint(
            "extra_attributes_json IS NULL OR json_valid(extra_attributes_json)",
            name="ck_products_extra_attributes_json_valid",
        ),
        sa.CheckConstraint(
            "normalization_confidence IN ('high','ambiguous','unknown')",
            name="ck_products_normalization_confidence_valid",
        ),
        sa.CheckConstraint(
            "reference_price_vnd IS NULL OR reference_price_vnd >= 0",
            name="ck_products_reference_price_non_negative",
        ),
        sa.CheckConstraint(
            "reference_price_scope IN ('provider_default_feed','branch_verified','unknown')",
            name="ck_products_reference_price_scope_valid",
        ),
        sa.CheckConstraint(
            "reference_availability IN ('in_stock','out_of_stock','unknown')",
            name="ck_products_reference_availability_valid",
        ),
        sa.CheckConstraint(
            "lifecycle_status IN ('ACTIVE','INACTIVE')",
            name="ck_products_lifecycle_status_valid",
        ),
        sa.CheckConstraint(
            "effective_category_id IS NOT NULL "
            "AND auto_category_id IS NOT NULL "
            "AND effective_category_id = COALESCE(manual_category_id, auto_category_id)",
            name="ck_products_effective_category_consistent",
        ),
        sa.ForeignKeyConstraint(
            ["provider_id"], ["providers.id"], name="fk_products_provider_id_providers", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["auto_category_id"],
            ["categories.id"],
            name="fk_products_auto_category_id_categories",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["manual_category_id"],
            ["categories.id"],
            name="fk_products_manual_category_id_categories",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["effective_category_id"],
            ["categories.id"],
            name="fk_products_effective_category_id_categories",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_products"),
        sa.UniqueConstraint("provider_id", "source_product_id", name="uq_products_provider_source"),
    )
    op.create_index(
        "ix_products_barcode",
        "products",
        ["barcode"],
        sqlite_where=sa.text("barcode IS NOT NULL"),
    )
    op.create_index(
        "ix_products_effective_cat_pkg",
        "products",
        ["effective_category_id", "package_type", "lifecycle_status"],
    )
    op.create_index(
        "ix_products_brand_norm",
        "products",
        ["brand_normalized"],
        sqlite_where=sa.text("brand_normalized IS NOT NULL"),
    )
    op.create_index(
        "ix_products_ref_price",
        "products",
        ["reference_price_vnd"],
        sqlite_where=sa.text("reference_price_vnd IS NOT NULL"),
    )
    op.create_index(
        "ix_products_lifecycle_last_seen",
        "products",
        ["provider_id", "lifecycle_status", "last_seen_at"],
    )
    op.create_index("ix_products_auto_category", "products", ["auto_category_id"])
    op.create_index(
        "ix_products_manual_category",
        "products",
        ["manual_category_id"],
        sqlite_where=sa.text("manual_category_id IS NOT NULL"),
    )

    # 8. product_price_history
    op.create_table(
        "product_price_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("sync_run_id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=16), nullable=False),
        sa.Column("price_vnd", sa.Integer(), nullable=False),
        sa.Column("previous_price_vnd", sa.Integer(), nullable=True),
        sa.Column("source_store_code", sa.String(length=64), nullable=True),
        sa.Column("observed_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('initial','change')", name="ck_product_price_history_event_type_valid"
        ),
        sa.CheckConstraint("price_vnd >= 0", name="ck_product_price_history_price_vnd_non_negative"),
        sa.CheckConstraint(
            "previous_price_vnd IS NULL OR previous_price_vnd >= 0",
            name="ck_product_price_history_previous_price_non_negative",
        ),
        sa.CheckConstraint(
            "(event_type = 'initial' AND previous_price_vnd IS NULL) OR "
            "(event_type = 'change' AND previous_price_vnd IS NOT NULL "
            "AND price_vnd != previous_price_vnd)",
            name="ck_product_price_history_event_type_previous_price_consistent",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name="fk_product_price_history_product_id_products",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sync_run_id"],
            ["sync_runs.id"],
            name="fk_product_price_history_sync_run_id_sync_runs",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_product_price_history"),
    )
    op.create_index(
        "ix_price_history_product_obs",
        "product_price_history",
        ["product_id", sa.text("observed_at DESC")],
    )
    op.create_index("ix_price_history_observed_at", "product_price_history", ["observed_at"])

    # 9. manual_branch_prices
    op.create_table(
        "manual_branch_prices",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("branch_id", sa.Integer(), nullable=False),
        sa.Column("price_vnd", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(length=200), nullable=True),
        sa.Column("observed_at", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint("price_vnd >= 0", name="ck_manual_branch_prices_price_vnd_non_negative"),
        sa.CheckConstraint(
            "note IS NULL OR length(note) <= 200", name="ck_manual_branch_prices_note_max_length"
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name="fk_manual_branch_prices_product_id_products",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id"],
            ["branches.id"],
            name="fk_manual_branch_prices_branch_id_branches",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_manual_branch_prices"),
        sa.UniqueConstraint("product_id", "branch_id", name="uq_manual_prices_product_branch"),
    )
    op.create_index(
        "ix_manual_prices_branch_product",
        "manual_branch_prices",
        ["branch_id", "product_id", "price_vnd"],
    )

    # 10. sync_conflicts
    op.create_table(
        "sync_conflicts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("sync_run_id", sa.Integer(), nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("source_product_id", sa.String(length=64), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=True),
        sa.Column("conflict_field", sa.String(length=64), nullable=False),
        sa.Column("conflicting_values_json", sa.Text(), nullable=False),
        sa.Column("resolution_action", sa.String(length=32), nullable=False),
        sa.Column("resolved_value", sa.Text(), nullable=True),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "json_valid(conflicting_values_json)",
            name="ck_sync_conflicts_conflicting_values_json_valid",
        ),
        sa.CheckConstraint(
            "resolution_action IN ('preserved_existing','set_unknown','merged_non_conflicting')",
            name="ck_sync_conflicts_resolution_action_valid",
        ),
        sa.ForeignKeyConstraint(
            ["sync_run_id"],
            ["sync_runs.id"],
            name="fk_sync_conflicts_sync_run_id_sync_runs",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["provider_id"],
            ["providers.id"],
            name="fk_sync_conflicts_provider_id_providers",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name="fk_sync_conflicts_product_id_products",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_sync_conflicts"),
    )
    op.create_index("ix_sync_conflicts_run_id", "sync_conflicts", ["sync_run_id"])

    # 11. shopping_lists
    op.create_table(
        "shopping_lists",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("branch_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default=sa.text("'DRAFT'")),
        sa.Column("started_at", sa.String(length=32), nullable=True),
        sa.Column("completed_at", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "length(trim(name)) BETWEEN 1 AND 120", name="ck_shopping_lists_name_length_valid"
        ),
        sa.CheckConstraint(
            "status IN ('DRAFT','SHOPPING','COMPLETED')", name="ck_shopping_lists_status_valid"
        ),
        sa.CheckConstraint(
            "status != 'COMPLETED' OR completed_at IS NOT NULL",
            name="ck_shopping_lists_completed_at_required",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id"],
            ["branches.id"],
            name="fk_shopping_lists_branch_id_branches",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_shopping_lists"),
    )
    op.create_index(
        "ix_shopping_lists_status_updated",
        "shopping_lists",
        ["status", sa.text("updated_at DESC")],
    )

    # 12. shopping_list_items
    op.create_table(
        "shopping_list_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("shopping_list_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=True),
        sa.Column("item_type", sa.String(length=16), nullable=False),
        sa.Column("name_snapshot", sa.String(length=255), nullable=False),
        sa.Column("selling_unit_snapshot", sa.String(length=32), nullable=True),
        sa.Column("packaging_snapshot", sa.String(length=120), nullable=True),
        sa.Column("quantity_mode", sa.String(length=16), nullable=False, server_default=sa.text("'packaged'")),
        sa.Column("quantity_scaled", sa.Integer(), nullable=False),
        sa.Column("estimated_unit_price_vnd", sa.Integer(), nullable=True),
        sa.Column("price_source", sa.String(length=24), nullable=False, server_default=sa.text("'unknown'")),
        sa.Column("is_price_manually_edited", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_collected", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "item_type IN ('catalog','manual')", name="ck_shopping_list_items_item_type_valid"
        ),
        sa.CheckConstraint(
            "length(trim(name_snapshot)) BETWEEN 1 AND 255",
            name="ck_shopping_list_items_name_snapshot_length_valid",
        ),
        sa.CheckConstraint(
            "quantity_mode IN ('packaged','weight')", name="ck_shopping_list_items_quantity_mode_valid"
        ),
        sa.CheckConstraint(
            "quantity_scaled > 0 AND quantity_scaled <= 100000000",
            name="ck_shopping_list_items_quantity_scaled_range",
        ),
        sa.CheckConstraint(
            "estimated_unit_price_vnd IS NULL OR estimated_unit_price_vnd >= 0",
            name="ck_shopping_list_items_estimated_unit_price_non_negative",
        ),
        sa.CheckConstraint(
            "price_source IN ('manual_branch','reference','manual_item','unknown')",
            name="ck_shopping_list_items_price_source_valid",
        ),
        sa.CheckConstraint(
            "is_price_manually_edited IN (0, 1)",
            name="ck_shopping_list_items_is_price_manually_edited_bool",
        ),
        sa.CheckConstraint("is_collected IN (0, 1)", name="ck_shopping_list_items_is_collected_bool"),
        sa.CheckConstraint("sort_order >= 0", name="ck_shopping_list_items_sort_order_non_negative"),
        sa.CheckConstraint(
            "(item_type = 'catalog' AND product_id IS NOT NULL) OR "
            "(item_type = 'manual' AND product_id IS NULL)",
            name="ck_shopping_list_items_item_type_product_id_consistent",
        ),
        sa.CheckConstraint(
            "quantity_mode != 'packaged' OR quantity_scaled % 1000 = 0",
            name="ck_shopping_list_items_packaged_whole_units",
        ),
        sa.CheckConstraint(
            "(estimated_unit_price_vnd IS NULL AND price_source = 'unknown') OR "
            "(estimated_unit_price_vnd IS NOT NULL AND price_source != 'unknown')",
            name="ck_shopping_list_items_price_and_source_consistent",
        ),
        sa.ForeignKeyConstraint(
            ["shopping_list_id"],
            ["shopping_lists.id"],
            name="fk_shopping_list_items_shopping_list_id_shopping_lists",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name="fk_shopping_list_items_product_id_products",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_shopping_list_items"),
    )
    op.create_index(
        "uq_shopping_list_items_list_product",
        "shopping_list_items",
        ["shopping_list_id", "product_id"],
        unique=True,
        sqlite_where=sa.text("product_id IS NOT NULL"),
    )
    op.create_index(
        "ix_shopping_list_items_list_sort",
        "shopping_list_items",
        ["shopping_list_id", "sort_order", "id"],
    )
    op.create_index(
        "ix_shopping_list_items_product",
        "shopping_list_items",
        ["product_id"],
        sqlite_where=sa.text("product_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_table("shopping_list_items")
    op.drop_table("shopping_lists")
    op.drop_table("sync_conflicts")
    op.drop_table("manual_branch_prices")
    op.drop_table("product_price_history")
    op.drop_table("products")
    op.drop_table("app_settings")
    op.drop_table("sync_runs")
    op.drop_table("source_category_mappings")
    op.drop_table("branches")
    op.execute("UPDATE categories SET parent_id = NULL")
    op.drop_table("categories")
    op.drop_table("providers")
