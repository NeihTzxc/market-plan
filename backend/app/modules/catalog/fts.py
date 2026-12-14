"""Service-managed SQLite FTS5 indexing infrastructure for products (TQ-14, ADR-008).

Future mutation paths that MUST invoke ProductFtsService within the same database transaction:
1. Product synchronization upsert (insert/update product metadata or auto_category_id).
2. Manual product category override (PUT /api/v1/products/{product_id}/category).
3. Reset product category to automatic (DELETE /api/v1/products/{product_id}/category).
4. Category rename (PATCH /api/v1/categories/{category_id}) affecting products in that subtree.
5. Explicit administrative/maintenance FTS5 index rebuild.

This module intentionally does NOT implement full search ranking, query parsing,
synonym dictionaries, or search REST endpoints (deferred to Phase 06).
"""

import re
import unicodedata

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.modules.catalog.models import Product
from app.modules.categories.models import Category

_WHITESPACE_RE = re.compile(r"\s+")


def fold_vietnamese_text(value: str | None) -> str:
    """Normalize Vietnamese text for diacritic-insensitive FTS5 indexing.

    Handles Unicode NFC, lowercasing, explicit Vietnamese 'đ'/'Đ' -> 'd' mapping
    (which SQLite unicode61 does not fold), NFD combining-mark stripping, and
    whitespace collapsing.
    """
    if not value:
        return ""
    normalized = unicodedata.normalize("NFC", value).lower()
    normalized = normalized.replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", normalized)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return _WHITESPACE_RE.sub(" ", stripped).strip()


class ProductFtsService:
    """Centralized service managing the content-storing `products_fts` virtual table.

    All methods participate in the caller's SQLAlchemy Session transaction and
    NEVER call `session.commit()` independently so relational product writes and
    FTS5 updates commit or roll back atomically.
    """

    @staticmethod
    def upsert_product_index(
        session: Session,
        product: Product,
        *,
        category_terms: str = "",
        synonyms: str = "",
    ) -> None:
        """Insert or replace the FTS5 entry for a product using its stable primary key."""
        if product.id is None:
            raise ValueError("Product must be flushed with a non-null id before FTS5 indexing.")

        name_raw = (product.normalized_name or product.source_name).lower().strip()
        name_folded = fold_vietnamese_text(product.normalized_name or product.source_name)
        brand_folded = fold_vietnamese_text(product.brand_normalized or product.brand_raw)
        category_folded = fold_vietnamese_text(category_terms)
        synonyms_folded = fold_vietnamese_text(synonyms)

        session.execute(
            text("DELETE FROM products_fts WHERE rowid = :rowid"),
            {"rowid": product.id},
        )
        session.execute(
            text(
                """
                INSERT INTO products_fts (
                    rowid,
                    name_raw,
                    name_folded,
                    brand_folded,
                    category_folded,
                    synonyms_folded
                ) VALUES (
                    :rowid,
                    :name_raw,
                    :name_folded,
                    :brand_folded,
                    :category_folded,
                    :synonyms_folded
                )
                """
            ),
            {
                "rowid": product.id,
                "name_raw": name_raw,
                "name_folded": name_folded,
                "brand_folded": brand_folded,
                "category_folded": category_folded,
                "synonyms_folded": synonyms_folded,
            },
        )

    @staticmethod
    def delete_product_index(session: Session, product_id: int) -> None:
        """Delete the FTS5 entry corresponding to a product primary key."""
        session.execute(
            text("DELETE FROM products_fts WHERE rowid = :rowid"),
            {"rowid": product_id},
        )

    @classmethod
    def rebuild_index(cls, session: Session) -> int:
        """Rebuild the entire `products_fts` table from canonical relational records."""
        session.execute(text("DELETE FROM products_fts"))

        categories_by_id = {
            category.id: category for category in session.scalars(select(Category)).all()
        }
        products = session.scalars(select(Product).order_by(Product.id)).all()

        for product in products:
            category_parts: list[str] = []
            category = categories_by_id.get(product.effective_category_id)
            while category is not None:
                category_parts.append(category.name)
                category = (
                    categories_by_id.get(category.parent_id)
                    if category.parent_id is not None
                    else None
                )
            cls.upsert_product_index(
                session,
                product,
                category_terms=" ".join(category_parts),
            )

        return len(products)

    @staticmethod
    def verify_integrity(session: Session) -> bool:
        """Run SQLite FTS5 internal integrity check and verify 1:1 row count with products."""
        session.execute(text("INSERT INTO products_fts(products_fts) VALUES('integrity-check')"))
        fts_count = session.execute(text("SELECT COUNT(*) FROM products_fts")).scalar_one()
        product_count = session.execute(text("SELECT COUNT(*) FROM products")).scalar_one()
        return int(fts_count) == int(product_count)
