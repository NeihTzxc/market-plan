"""Alembic migration upgrade, downgrade, re-upgrade, and schema inspection tests."""

from pathlib import Path

from sqlalchemy import inspect, text

from app.core.config import Settings
from app.database.session import create_database_engine
from tests.conftest import run_alembic_command

EXPECTED_RELATIONAL_TABLES = {
    "providers",
    "branches",
    "categories",
    "source_category_mappings",
    "products",
    "product_price_history",
    "manual_branch_prices",
    "shopping_lists",
    "shopping_list_items",
    "sync_runs",
    "sync_conflicts",
    "app_settings",
}


def test_alembic_upgrade_downgrade_and_reupgrade(tmp_path: Path) -> None:
    """Migrations must cleanly upgrade, create all 12 tables + FTS5, downgrade, and re-upgrade."""
    db_file = tmp_path / "disposable_migrations.db"
    db_url = f"sqlite:///{db_file}"

    # 1. Clean upgrade to head
    run_alembic_command(db_url, "upgrade", "head")
    engine = create_database_engine(Settings(database_url=db_url))
    try:
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        assert EXPECTED_RELATIONAL_TABLES.issubset(table_names)
        assert "products_fts" in table_names

        # Verify key partial & composite indexes exist
        product_indexes = {idx["name"] for idx in inspector.get_indexes("products")}
        assert {
            "ix_products_barcode",
            "ix_products_effective_cat_pkg",
            "ix_products_brand_norm",
            "ix_products_ref_price",
            "ix_products_lifecycle_last_seen",
            "ix_products_auto_category",
            "ix_products_manual_category",
        }.issubset(product_indexes)

        sync_indexes = {idx["name"] for idx in inspector.get_indexes("sync_runs")}
        assert {"uq_sync_runs_one_running", "ix_sync_runs_provider_started"}.issubset(sync_indexes)

        item_indexes = {idx["name"] for idx in inspector.get_indexes("shopping_list_items")}
        assert {
            "uq_shopping_list_items_list_product",
            "ix_shopping_list_items_list_sort",
            "ix_shopping_list_items_product",
        }.issubset(item_indexes)

        # Verify foreign_keys pragma is enabled
        with engine.connect() as conn:
            assert conn.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    finally:
        engine.dispose()

    # 2. Downgrade FTS5 revision only -> relational tables stay, products_fts gone
    run_alembic_command(db_url, "downgrade", "0001_initial_domain_schema")
    engine = create_database_engine(Settings(database_url=db_url))
    try:
        table_names = set(inspect(engine).get_table_names())
        assert EXPECTED_RELATIONAL_TABLES.issubset(table_names)
        assert "products_fts" not in table_names
    finally:
        engine.dispose()

    # 3. Downgrade to base -> all 12 domain tables dropped
    run_alembic_command(db_url, "downgrade", "base")
    engine = create_database_engine(Settings(database_url=db_url))
    try:
        table_names = set(inspect(engine).get_table_names())
        assert EXPECTED_RELATIONAL_TABLES.isdisjoint(table_names)
    finally:
        engine.dispose()

    # 4. Re-upgrade to head -> everything restored cleanly
    run_alembic_command(db_url, "upgrade", "head")
    engine = create_database_engine(Settings(database_url=db_url))
    try:
        table_names = set(inspect(engine).get_table_names())
        assert EXPECTED_RELATIONAL_TABLES.issubset(table_names)
        assert "products_fts" in table_names
    finally:
        engine.dispose()
