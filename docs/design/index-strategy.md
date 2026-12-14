# Database Index Strategy – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Target Capacity:** Up to 100,000 products (`NFR-02`), target P95 search latency `< 100 ms` (`NFR-03`)  
**Note:** Expected benefits below are architectural expectations; actual latency must be verified using the `EXPLAIN QUERY PLAN` and benchmark procedure in Section 3 and [testing-strategy.md](./testing-strategy.md).

---

## 1. Index Inventory

Primary keys (`INTEGER PRIMARY KEY`) and single-column `UNIQUE` constraints (`providers.code`, `categories.code`, `categories.slug`) create automatic SQLite B-tree indexes. The table below documents every explicit unique, composite, and partial index proposed for V1.0.

| Index Name | Table | Indexed Columns (and Partial Filter) | Type | Target Query Pattern | Expected Benefit | Write Overhead | Related Reqs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `uq_branches_provider_source` | `branches` | `(provider_id, source_branch_id)` | Unique | Branch upsert during sync; provider branch lookup | O(log N) upsert & uniqueness enforcement | Minimal (~45 rows) | `FR-02-02`, `FR-08-02` |
| `ix_categories_parent_sort` | `categories` | `(parent_id, sort_order)` | Non-unique | Loading category tree & children in display order | Avoids temp sort on tree rendering | Minimal (<100 rows) | `FR-04-01`, `OQ-01` |
| `uq_categories_single_fallback` | `categories` | `(is_system_fallback) WHERE is_system_fallback = 1` | Partial Unique | Guarantees at most one `CAT-00` fallback row | DB-level invariant enforcement | Negligible | `BR-CAT-04` |
| `uq_source_cat_map_provider_key` | `source_category_mappings` | `(provider_id, source_category_key)` | Unique | Lookup default category during normalization | O(log N) mapping lookup | Minimal (~28 rows) | `FR-04-02` |
| `uq_products_provider_source` | `products` | `(provider_id, source_product_id)` | Unique | Sync product upsert & provider-scoped identity | O(log N) sync upsert; enforces uniqueness | 1 B-tree update per sync upsert | `FR-08-03`, `FR-08-06` |
| `ix_products_barcode` | `products` | `(barcode) WHERE barcode IS NOT NULL` | Partial Non-unique | Exact EAN-13/GTIN barcode lookup (`FR-05-04`) | Direct index seek for barcode search instead of FTS/scan | Low; skips NULL barcodes | `FR-05-04`, `FR-03-05` |
| `ix_products_effective_cat_pkg` | `products` | `(effective_category_id, package_type, lifecycle_status)` | Composite | Primary acceptance scenario (`AC-A`): filter by category (+ descendants) + `package_type` + active status | Index range scan directly covering `Sữa tươi` + `carton` + `active` | Moderate (updated on sync & recat) | `FR-05-05`, `FR-05-07`, `AC-A`, `OQ-02` |
| `ix_products_brand_norm` | `products` | `(brand_normalized) WHERE brand_normalized IS NOT NULL` | Partial Non-unique | Multi-select brand facet filter (`FR-05-06`) | Index seek for brand filtering; excludes NULL generic brands | Low | `FR-05-06` |
| `ix_products_ref_price` | `products` | `(reference_price_vnd) WHERE reference_price_vnd IS NOT NULL` | Partial Non-unique | Price range filtering (`min_price`/`max_price`) and selling-price sort when no manual overrides dominate | Range scan over priced products; ignores unknown (`NULL`) prices | Low | `FR-05-09`, `FR-05-11` |
| `ix_products_lifecycle_last_seen` | `products` | `(provider_id, lifecycle_status, last_seen_at)` | Composite | Identifying stale/missing products per provider (`OQ-04`) and Dashboard active count (`FR-01-01`) | Fast count and missing-item review queries | Low | `FR-01-01`, `OQ-04`, `BR-SYNC-06` |
| `ix_products_auto_category` | `products` | `(auto_category_id)` | Non-unique | FK delete guard & category product counts | Prevents full table scan on category `ON DELETE RESTRICT` check | Low | `FR-04-06` |
| `ix_products_manual_category` | `products` | `(manual_category_id) WHERE manual_category_id IS NOT NULL` | Partial Non-unique | FK delete guard & auditing manually recategorized products | Tiny index (only manually overridden rows) | Negligible | `FR-04-04`, `OQ-02` |
| `uq_manual_prices_product_branch` | `manual_branch_prices` | `(product_id, branch_id)` | Unique | Resolving manual price override for `(product, branch)` | Direct covering lookup during `LEFT JOIN` price resolution | Minimal (user-entered rows) | `BD-01`, `BR-PRICE-03`, `BR-PRICE-10` |
| `ix_manual_prices_branch_product` | `manual_branch_prices` | `(branch_id, product_id, price_vnd)` | Covering Non-unique | Branch-scoped catalog browse/filter (`LEFT JOIN manual_branch_prices ON branch_id = :b AND product_id = p.id`) | Covering index lookup for all overrides at the selected branch | Minimal | `FR-05-09`, `FR-06-03`, `BR-PRICE-10` |
| `ix_price_history_product_obs` | `product_price_history` | `(product_id, observed_at DESC)` | Composite | Fetching chronological price history for a product (`SCR-03`) | Index range scan already ordered newest-first | Low (only on price changes) | `FR-06-06`, `BD-05` |
| `ix_price_history_observed_at` | `product_price_history` | `(observed_at)` | Non-unique | 12-month retention cleanup (`DELETE WHERE observed_at < :cutoff`) | Range scan for expired rows instead of full table scan | Low | `OQ-06`, `BR-PRICE-11` |
| `ix_shopping_lists_status_updated` | `shopping_lists` | `(status, updated_at DESC)` | Composite | Dashboard active lists (`DRAFT`/`SHOPPING`) & completed list archive (`SCR-05`) | Fast filtered list retrieval in recency order | Minimal | `FR-01-04`, `FR-07-11` |
| `uq_shopping_list_items_list_product` | `shopping_list_items` | `(shopping_list_id, product_id) WHERE product_id IS NOT NULL` | Partial Unique | Prevents duplicate catalog lines per list (`OQ-08`) while allowing multiple manual items (`product_id IS NULL`) | Enforces `BR-SHOP-13` at DB level + fast upsert check | Minimal | `FR-07-04`, `OQ-08`, `BR-SHOP-13` |
| `ix_shopping_list_items_list_sort` | `shopping_list_items` | `(shopping_list_id, sort_order, id)` | Composite | Loading all items of a shopping list (`SCR-06`) | Single range scan per list | Minimal | `FR-07-08`, `FR-07-09` |
| `ix_shopping_list_items_product` | `shopping_list_items` | `(product_id) WHERE product_id IS NOT NULL` | Partial Non-unique | FK `ON DELETE RESTRICT` verification | Avoids table scan on product FK checks | Minimal | `BR-SYNC-06` |
| `uq_sync_runs_one_running` | `sync_runs` | `(provider_id) WHERE execution_status = 'RUNNING'` | Partial Unique | Single-flight synchronization lock (`BR-SYNC-03`) | Atomic DB-level concurrency rejection (`409`) | Negligible | `FR-08-01`, `BR-SYNC-03` |
| `ix_sync_runs_provider_started` | `sync_runs` | `(provider_id, started_at DESC)` | Composite | Latest sync status for Dashboard (`FR-01-02`/`03`), sync history (`FR-08-11`), and 80% baseline lookup | Single index seek for latest run | Negligible | `FR-01-02`, `FR-08-11`, `OQ-04` |
| `ix_sync_conflicts_run_id` | `sync_conflicts` | `(sync_run_id)` | Non-unique | Viewing conflicts for a sync run | Direct range scan | Negligible | `OQ-03`, `BR-SYNC-13` |

---

## 2. Deliberately Omitted Indexes

To keep write overhead low during batch synchronization (up to 100,000 products):
- No individual indexes on `sugar_level`, `flavor`, `milk_processing`, `unit_volume_ml`, `unit_weight_g`, `total_volume_ml`, or `total_weight_g`. These attributes are always applied alongside `effective_category_id` (e.g., `Sữa tươi` has ~50–500 items) or FTS5 search, where SQLite filters the already-small candidate set in microseconds.
- No index on `description`, `source_url`, `source_image_url`, or `extra_attributes_json`.

---

## 3. Representative Queries & `EXPLAIN QUERY PLAN` Validation Procedure

### Representative Query 1: Milk Carton Discovery (`AC-A`) + Effective Price + Unit Price Sort (`AC-I`)
```sql
SELECT
    p.id,
    p.normalized_name,
    COALESCE(mbp.price_vnd, p.reference_price_vnd) AS effective_price_vnd,
    CASE
        WHEN COALESCE(mbp.price_vnd, p.reference_price_vnd) IS NOT NULL
         AND p.normalization_confidence = 'high'
         AND p.total_volume_ml IS NOT NULL AND p.total_volume_ml > 0
        THEN (COALESCE(mbp.price_vnd, p.reference_price_vnd) * 1000.0) / p.total_volume_ml
        ELSE NULL
    END AS price_per_liter_sort
FROM products p
LEFT JOIN manual_branch_prices mbp
    ON mbp.branch_id = :branch_id AND mbp.product_id = p.id
WHERE p.lifecycle_status = 'active'
  AND p.effective_category_id IN (:cat_ids)
  AND p.package_type = 'carton'
ORDER BY (price_per_liter_sort IS NULL) ASC, price_per_liter_sort ASC, p.id ASC
LIMIT 24 OFFSET 0;
```
**Expected Plan:** `SEARCH p USING INDEX ix_products_effective_cat_pkg (effective_category_id=? AND package_type=? AND lifecycle_status=?)` -> `SEARCH mbp USING COVERING INDEX ix_manual_prices_branch_product (branch_id=? AND product_id=?)` -> `USE TEMP B-TREE FOR ORDER BY` (tiny candidate set).

### Representative Query 2: Exact Barcode Lookup (`FR-05-04`)
```sql
SELECT * FROM products WHERE barcode = :barcode AND lifecycle_status = 'active';
```
**Expected Plan:** `SEARCH products USING INDEX ix_products_barcode (barcode=?)`.

### Representative Query 3: 12-Month Retention Cleanup (`OQ-06`)
```sql
DELETE FROM product_price_history WHERE observed_at < :cutoff_utc;
```
**Expected Plan:** `SEARCH product_price_history USING INDEX ix_price_history_observed_at (observed_at<?)`.

### Validation Procedure (Phase 05/06)
1. Seed a test SQLite database with 12,000 and 100,000 synthetic products matching realistic Vietnamese grocery category distributions.
2. Run `ANALYZE;` so SQLite populates `sqlite_stat1`.
3. Execute `EXPLAIN QUERY PLAN` for all 6 representative queries (category+packaging, FTS5+category, barcode, price history, retention delete, shopping list load) and assert no unintended `SCAN products` occurs on indexed predicates.
4. Measure warm-cache and cold-cache P50/P95/P99 latencies against the `< 100 ms` P95 target (`NFR-03`).
