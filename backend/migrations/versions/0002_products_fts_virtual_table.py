"""Create content-storing SQLite FTS5 virtual table for product search (TQ-14).

Revision ID: 0002_products_fts_virtual_table
Revises: 0001_initial_domain_schema
Create Date: 2026-12-14
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_products_fts_virtual_table"
down_revision: str | None = "0001_initial_domain_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE VIRTUAL TABLE products_fts USING fts5(
            name_raw,
            name_folded,
            brand_folded,
            category_folded,
            synonyms_folded,
            tokenize = 'unicode61 remove_diacritics 0'
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS products_fts")
