"""Service-managed SQLite FTS5 indexing, rollback, and Vietnamese folding tests (TQ-14)."""

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database.models import Category, Product, Provider
from app.database.seed import seed_initial_data
from app.modules.catalog.fts import ProductFtsService, fold_vietnamese_text


def test_vietnamese_text_folding_handles_diacritics_and_d_stroke() -> None:
    assert (
        fold_vietnamese_text("Thùng 12 lốc 4 sữa tươi Dalatmilk ít đường 180ml")
        == "thung 12 loc 4 sua tuoi dalatmilk it duong 180ml"
    )
    assert fold_vietnamese_text("ĐẬU NÀNH ĐEN KHÔNG ĐƯỜNG") == "dau nanh den khong duong"
    assert fold_vietnamese_text(None) == ""


def test_fts5_insert_update_delete_rebuild_and_no_duplicates(db_session: Session) -> None:
    seed_initial_data(db_session)
    provider = db_session.scalar(select(Provider).where(Provider.code == "go_market"))
    fresh_milk = db_session.scalar(select(Category).where(Category.code == "CAT-03-01"))
    assert provider is not None and fresh_milk is not None

    product = Product(
        provider_id=provider.id,
        source_product_id="892001",
        source_name="Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml",
        normalized_name="Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml",
        brand_normalized="Dalat Milk",
        auto_category_id=fresh_milk.id,
        effective_category_id=fresh_milk.id,
    )
    db_session.add(product)
    db_session.flush()

    # Insert and re-upsert repeatedly -> must remain exactly 1 FTS row with stable rowid
    ProductFtsService.upsert_product_index(db_session, product, category_terms="Sữa tươi")
    ProductFtsService.upsert_product_index(db_session, product, category_terms="Sữa tươi")
    db_session.commit()

    assert ProductFtsService.verify_integrity(db_session) is True

    # Query folded Vietnamese text including đ -> d ("duong")
    matches = (
        db_session.execute(
            text("SELECT rowid FROM products_fts WHERE products_fts MATCH :q"),
            {"q": '"thung" AND "dalatmilk" AND "duong"'},
        )
        .scalars()
        .all()
    )
    assert matches == [product.id]

    # Update product & index with special characters (parameterized SQL safety)
    product.normalized_name = 'Sữa đậu nành "Fami" ít đường; DROP TABLE products;--'
    ProductFtsService.upsert_product_index(db_session, product, category_terms="Sữa hạt")
    db_session.commit()

    matches_after = (
        db_session.execute(
            text("SELECT rowid FROM products_fts WHERE products_fts MATCH :q"),
            {"q": '"dau" AND "nanh" AND "duong"'},
        )
        .scalars()
        .all()
    )
    assert matches_after == [product.id]

    # Rebuild from canonical records
    rebuilt = ProductFtsService.rebuild_index(db_session)
    db_session.commit()
    assert rebuilt == 1
    assert ProductFtsService.verify_integrity(db_session) is True

    # Delete index entry
    ProductFtsService.delete_product_index(db_session, product.id)
    db_session.commit()
    count = db_session.execute(text("SELECT COUNT(*) FROM products_fts")).scalar_one()
    assert count == 0


def test_fts5_rolls_back_atomically_with_product_transaction(db_session: Session) -> None:
    seed_initial_data(db_session)
    db_session.commit()

    provider = db_session.scalar(select(Provider).where(Provider.code == "go_market"))
    fresh_milk = db_session.scalar(select(Category).where(Category.code == "CAT-03-01"))
    assert provider is not None and fresh_milk is not None

    product = Product(
        provider_id=provider.id,
        source_product_id="rollback-test-1",
        source_name="Sữa tươi không đường",
        normalized_name="Sữa tươi không đường",
        auto_category_id=fresh_milk.id,
        effective_category_id=fresh_milk.id,
    )
    db_session.add(product)
    db_session.flush()
    ProductFtsService.upsert_product_index(db_session, product, category_terms="Sữa tươi")

    # Simulate transaction failure -> both product and FTS5 entry must roll back
    db_session.rollback()

    assert (
        db_session.scalar(select(Product).where(Product.source_product_id == "rollback-test-1"))
        is None
    )
    assert db_session.execute(text("SELECT COUNT(*) FROM products_fts")).scalar_one() == 0
