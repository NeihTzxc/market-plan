# SQLite FTS5 & Vietnamese Search Design – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Related Requirements:** `FR-05-01`–`FR-05-14`, `BR-SEARCH-01`–`BR-SEARCH-03`, `AC-A`, `AC-I`, `NFR-03`, `NFR-04`  
**Related ADR:** `ADR-008`

---

## 1. Vietnamese Normalization & Why Default `unicode61` Is Insufficient

SQLite's built-in `unicode61 remove_diacritics 2` tokenizer handles standard Latin combining marks, **but does NOT fold Vietnamese `đ` / `Đ` (`U+0111` / `U+0110`) to `d`** because `đ` is a distinct letter with a stroke rather than a base `d` + combining mark in Unicode NFD decomposition.

If we relied solely on `unicode61 remove_diacritics 2`, searching `"duong"` would **fail** to match `"đường"` (`ít đường`, `không đường`) and `"dau nanh"` would **fail** to match `"đậu nành"`.

### Deterministic Python Vietnamese Folding Pipeline (`fold_vietnamese_text`)
Both **at index time** and **at query time**, MarketPlan runs the exact same pure Python function (using stdlib `unicodedata` + `re`):
1. Unicode `NFC` normalization and `.lower()`.
2. Explicit Vietnamese stroke mapping: `đ -> d` (after lowercasing, covers both `đ` and `Đ`).
3. Retail spacing-typo repair (verified from Phase 02):
   - `khôngđường` -> `không đường`
   - `hộp100g` / `(\d+)(ml|l|g|kg)` -> normalized token boundary (`180ml` kept both joined `180ml` and split `180 ml` in synonyms so either query form matches).
4. Unicode `NFD` decomposition, strip all `Mn` (non-spacing mark) characters, and collapse non-alphanumeric punctuation to single spaces.

**Examples:**
- `"Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml"` -> `"thung 12 loc 4 sua tuoi tiet trung dalatmilk it duong 180ml"`
- `"Lô 4 sữa tươi organic Vinamilk 100% khôngđường 180ml"` -> `"lo 4 sua tuoi organic vinamilk 100 khong duong 180ml"`
- `"ĐẬU NÀNH ĐEN"` -> `"dau nanh den"`

---

## 2. FTS5 Virtual Table Structure & Content Strategy

### External-Content vs. Content-Storing Evaluation
- **External-content (`content='products'`)** requires storing duplicate folded/synonym text columns directly on `products` (bloating the main table) and is brittle if triggers drift during bulk upserts or category renames.
- **Content-storing FTS5 table *(Selected — `ADR-008`)*** stores only the pre-folded searchable text inside `products_fts`, keyed 1:1 by `rowid = products.id`. Keeps `products` clean, avoids SQLite trigger complexity on cross-table category name joins, and updates atomically inside the same service transaction as `products`.

### Virtual Table DDL (Documentation Example)
```sql
CREATE VIRTUAL TABLE products_fts USING fts5(
    name_raw,
    name_folded,
    brand_folded,
    category_folded,
    synonyms_folded,
    tokenize = 'unicode61 remove_diacritics 0'
);
```

| FTS5 Column | Source Content | BM25 Weight | Purpose |
| --- | --- | ---: | --- |
| `name_raw` | `products.normalized_name` (lowercased, accented) | `3.0` | Boosts exact accented Vietnamese matches |
| `name_folded` | `fold_vietnamese_text(products.normalized_name)` | `2.5` | Matches accented & unaccented Vietnamese (`sua tuoi`, `khong duong`, `thung`) |
| `brand_folded` | `fold_vietnamese_text(products.brand_normalized)` | `2.0` | Matches brand searches (`vinamilk`, `dalatmilk`, `th true milk`) |
| `category_folded` | `fold_vietnamese_text(effective_category.name + parent.name)` | `1.5` | **Enables `"sữa tươi thùng"` / `"sua tuoi thung"` to find fresh milk cartons classified under `Sữa tươi` even when `"tươi"` is missing from the GO! title!** |
| `synonyms_folded` | Deterministic retail synonyms derived from normalized attributes | `1.0` | Bridges `lốc`/`lô`, `bịch`/`túi`, `180ml`/`180 ml`, `1l`/`1 lit`/`1000ml`, `thùng`/`carton`, `ko duong`/`khong duong` |

### Curated Synonym Expansion Rules (Index Time)
- If `package_type == 'pack'` or token `loc`/`lo` present -> emit `loc lo`.
- If `package_type == 'pouch'` or token `bich`/`tui` present -> emit `bich tui`.
- If `package_type == 'carton'` -> emit `thung`.
- If `sugar_level == 'no_sugar'` -> emit `khong duong ko duong`.
- If `unit_volume_ml == 1000` -> emit `1l 1 lit 1000ml`.
- If `unit_volume_ml` is integer `N` (e.g., `180`) -> emit `180ml 180 ml`.

---

## 3. Safe FTS5 Query Construction & Escaping

User input from `GET /api/v1/products?q=...` is **never** interpolated raw into `MATCH`.

1. **Exact Barcode Short-Circuit (`FR-05-04`):** If `q.strip()` matches `^[0-9]{8,14}$`, skip FTS5 and query the relational B-tree index `ix_products_barcode` (`WHERE p.barcode = :q`).
2. **Tokenization & Sanitization:**
   - Pass `q` through `fold_vietnamese_text(q)`.
   - Split on whitespace into tokens `t_1, t_2, ..., t_k` (cap at 10 tokens; ignore empty tokens).
   - Strip all FTS5 special operators/syntax characters (`"`, `*`, `^`, `:`, `(`, `)`, `-`, `+`, `AND`, `OR`, `NOT`, `NEAR`) by wrapping every sanitized alphanumeric token in double quotes.
   - Apply prefix matching (`*`) **only** to the last token when `len(token) >= 2` (or to all tokens `>= 2` chars):
     - Example input: `"sữa tươi thùng"` -> folded tokens `["sua", "tuoi", "thung"]` -> safe FTS5 query: `"sua" AND "tuoi" AND "thung"*`.
     - Example malicious/malformed input: `'"thùng" OR NEAR(a,b) -foo:bar'` -> folded alphanumeric tokens `["thung", "or", "near", "a", "b", "foo", "bar"]` -> safely quoted literal tokens (zero FTS5 syntax errors).

---

## 4. Composing FTS5 with Structured Relational Filters & Ranking

```sql
SELECT p.id, bm25(products_fts, 3.0, 2.5, 2.0, 1.5, 1.0) AS rank_score
FROM products_fts
JOIN products p ON p.id = products_fts.rowid
LEFT JOIN manual_branch_prices mbp
    ON mbp.branch_id = :branch_id AND mbp.product_id = p.id
WHERE products_fts MATCH :safe_fts_query
  AND p.lifecycle_status = 'active'
  AND p.effective_category_id IN (:descendant_cat_ids)
  AND p.package_type IN (:package_types)
ORDER BY rank_score ASC, p.id ASC
LIMIT :page_size OFFSET :offset;
```
*(In SQLite FTS5, `bm25()` returns negative scores where more-negative = more relevant, so `ORDER BY rank_score ASC` places the most relevant hits first.)*

---

## 5. Index Synchronization, Rebuild & Integrity Verification

| Trigger Event | FTS5 Action (Inside Same Transaction) |
| --- | --- |
| Sync creates/updates product | `DELETE FROM products_fts WHERE rowid = :id; INSERT INTO products_fts(rowid, ...) VALUES (:id, ...);` |
| Manual category override / Reset to Auto | Update `products_fts` row for that single `product_id` so `category_folded` reflects the new effective category immediately. |
| Category renamed (`PATCH /categories/{id}`) | Re-index `products_fts` rows for products in that category (or its subtree). |
| Full Rebuild Maintenance | `DELETE FROM products_fts;` followed by batch `INSERT INTO products_fts` from `products JOIN categories` in one transaction. |
| Integrity Verification | `INSERT INTO products_fts(products_fts) VALUES('integrity-check');` + row count assertion `COUNT(products_fts) == COUNT(products)`. |

---

## 6. Vietnamese Search Verification Test Matrix

| # | Test Query / Filters | Expected Match Behavior |
| --- | --- | --- |
| 1 | `q="sữa tươi"` | Matches `Sữa tươi` products (including Dalatmilk/Vinamilk/NutiMilk/TH cartons whose titles omit `"tươi"` via `category_folded`), excludes `sữa tắm` / `socola sữa`. |
| 2 | `q="sua tuoi"` | Identical result set to accented `q="sữa tươi"`. |
| 3 | `q="sữa tươi thùng"` | Matches all fresh milk cartons (`Thùng 12 lốc 4 Dalatmilk`, `Thùng 12 lô 4 Vinamilk Green Farm`, `Thùng 48 NutiMilk`, `Thùng 48 bịch TH true Milk`). |
| 4 | `q="sua tuoi thung"` | Identical result set to #3. |
| 5 | `q="sữa không đường"` | Matches `không đường`, `khôngđường` (`id=64762`), and verifies `đ -> d` folding against `q="sua khong duong"`. |
| 6 | `q="thùng 48 hộp"` | Matches 48-unit cartons (`Thùng 48 sữa NutiMilk`, etc.). |
| 7 | `q="180ml"` | Matches both `180ml` and `180 ml` titles. |
| 8 | `q="8938503131923"` | Short-circuits to exact barcode index lookup -> returns Dalatmilk `g:id=892001`. |
| 9 | `category_id=<Sữa tươi>&package_type=carton` | Primary acceptance scenario `AC-A`: returns all fresh milk cartons, excludes 4-packs, single units, and `unknown` packaging. |
| 10 | `package_type=carton` with `unknown` items | Products with `package_type='unknown'` are strictly excluded (`BR-SEARCH-01`). |
| 11 | `q="sữa"` + non-food items (`sữa tắm`, `socola sữa`) | Non-food items are classified in `CAT-09`/`CAT-08` (never `CAT-03`); filtering by `CAT-03` excludes all 653 non-dairy `"sữa"` products. |
| 12 | `q='"" OR * (test) -foo:bar'` | Safely escaped; returns HTTP `200` with 0 or literal matches, never HTTP `500` FTS5 syntax error. |
