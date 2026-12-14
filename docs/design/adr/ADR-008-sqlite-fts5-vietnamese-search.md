# ADR-008: Content-Storing SQLite FTS5 with Python Vietnamese Folding

- **ID:** `ADR-008`
- **Status:** **Accepted** *(Approved `TQ-14`)*
- **Related Requirements:** `FR-05-01`–`FR-05-04`, `BR-SEARCH-03`, `AC-A`, `NFR-03`, `NFR-04`

## Context
Vietnamese shoppers search with and without diacritics (including `đ`/`Đ` as in `đường` / `duong` and `đậu nành` / `dau nanh`), use multi-keyword queries, and expect `"sữa tươi thùng"` to find fresh milk cartons even when GO! titles omit `"tươi"`. SQLite's built-in `unicode61 remove_diacritics 2` does not fold `đ`/`Đ` to `d`.

## Considered Alternatives
1. **Default FTS5 `unicode61 remove_diacritics 2` external-content table:** Fails `đ -> d` folding and cannot cleanly index cross-table `categories.name` or synonyms without duplicating columns onto `products`.
2. **External search engine (Meilisearch / Elasticsearch):** Explicitly excluded by `AGENTS.md` and `NFR-04`.
3. **Content-storing `products_fts` (`tokenize='unicode61 remove_diacritics 0'`) populated via deterministic Python Vietnamese folding inside service transactions *(Proposed)*:** Full control over `đ/Đ -> d`, typo repair, category-term indexing, and safe query escaping.

## Proposed Decision
- Create content-storing `products_fts` keyed 1:1 on `rowid = products.id` with columns `name_raw`, `name_folded`, `brand_folded`, `category_folded`, and `synonyms_folded`.
- Run identical deterministic Python folding (`NFC -> lower -> đ->d -> typo repair -> NFD strip Mn`) at index and query time.
- Short-circuit 8–14 digit numeric queries to relational `ix_products_barcode`; quote all FTS5 tokens to prevent syntax injection.

## Rationale
Guarantees accurate Vietnamese search including `đ`/`Đ`, enables `AC-A` text + category discovery, keeps `products` free of folded shadow columns, and avoids trigger drift.

## Consequences
- Application services mutating `products` or `categories.name` must update `products_fts` within the same transaction; a rebuild helper and `integrity-check` command provide full recovery if ever needed.
