# Technical Testing Strategy – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Tooling:** Pytest (Backend), Vitest (Frontend), SQLite in-memory & file-backed WAL test databases  
**Status:** Proposed Test Plan (**No production tests implemented in Phase 04; no performance benchmarks claimed**)

---

## 1. Database & Schema Integrity Tests (`DB-*`)

| Test ID | Scope | Verification Assertion |
| --- | --- | --- |
| `T-DB-01` | PKs, FKs & `PRAGMA foreign_keys=ON` | Inserting invalid FKs fails; deleting referenced `providers`/`branches`/`categories`/`products` fails with `IntegrityError` (`ON DELETE RESTRICT`). |
| `T-DB-02` | Category Hierarchy & Cycle Guard | 3+ level nesting succeeds; direct self-parenting fails DB `CHECK`; 2-node and 3-node cycles rejected by service with `INVALID_CATEGORY_HIERARCHY` (`OQ-01`). |
| `T-DB-03` | Manual Classification Precedence | `effective_category_id != COALESCE(manual_category_id, auto_category_id)` fails DB `CHECK`; Reset to Auto clears `manual_category_id` and restores `auto_category_id` (`OQ-02`). |
| `T-DB-04` | Nullable Prices & Non-Negative VND | `reference_price_vnd = NULL` allowed; negative price fails `CHECK`; `estimated_unit_price_vnd = NULL` requires `price_source = 'unknown'`. |
| `T-DB-05` | Fixed-Point Quantity Constraints | `quantity_scaled <= 0` or `> 100_000_000` rejected; `quantity_mode='packaged'` with `quantity_scaled=1500` fails DB `CHECK`; `weight` mode allows `500`, `1250`, `125` (`OQ-07`). |
| `T-DB-06` | Partial Unique Index on List Items | Duplicate `(shopping_list_id, product_id)` rejected by DB; multiple manual items (`product_id IS NULL`) allowed in same list (`OQ-08`). |
| `T-DB-07` | Completed List Preservation | `COMPLETED` list requires non-null `completed_at`; service blocks all item/list mutations and deletion (`BR-SHOP-09`). |

---

## 2. FTS5 & Vietnamese Search Tests (`SRCH-*`)

| Test ID | Scope | Verification Assertion |
| --- | --- | --- |
| `T-SRCH-01` | Accented & Unaccented Equivalence | `q="sữa tươi"` and `q="sua tuoi"` return identical product IDs; `q="sữa tươi thùng"` and `q="sua tuoi thung"` match all 4 fresh milk carton lines (`AC-A`). |
| `T-SRCH-02` | Vietnamese `đ` / `Đ` Folding | `q="khong duong"` matches `"không đường"`, `"khôngđường"` (`id=64762`), and `"ĐƯỜNG"`; `q="dau nanh"` matches `"đậu nành"`. |
| `T-SRCH-03` | Multi-Keyword & Token Order | `q="180ml dalatmilk thùng"` matches `g:id=892001` identically to `q="thùng dalatmilk 180ml"`. |
| `T-SRCH-04` | Exact Barcode Short-Circuit | `q="8938503131923"` uses `ix_products_barcode` and returns exact product. |
| `T-SRCH-05` | Structured Filters & Unknown Exclusion | `category_id=Sữa tươi` + `package_type=carton` returns all fresh milk cartons (even without `"tươi"` in title) and excludes `package_type='unknown'`, 4-packs, and non-food `"sữa"` (`AC-A`, `BR-SEARCH-01`). |
| `T-SRCH-06` | Unit-Price Sorting | `sort=unit_price_liter_asc` orders `42,235 -> 47,106 -> 47,639 VND/L` and places gram-based & ambiguous items last (`AC-I`). |
| `T-SRCH-07` | Malformed FTS5 Input & Index Consistency | Queries with `"`, `*`, `NEAR()`, `-foo:bar` return `200 OK` without syntax error; `products_fts` passes `integrity-check` after sync and manual recategorization. |

---

## 3. Synchronization & Conflict Resolution Tests (`SYNC-*`)

| Test ID | Scope | Verification Assertion |
| --- | --- | --- |
| `T-SYNC-01` | Idempotent Fixture Sync | Running fixture sync twice produces identical product count (`11,992` or fixture count), zero duplicate rows, zero duplicate price history (`AC-J`, `BR-SYNC-04`). |
| `T-SYNC-02` | Row-Order-Independent Conflicts | Shuffling XML rows in reverse/random order produces identical DB state and `sync_conflicts` rows (`OQ-03`). |
| `T-SYNC-03` | Conflicting Prices (Existing vs. New) | Existing product preserves prior valid price; new product gets `reference_price_vnd=NULL`; zero false `product_price_history` rows created; conflicts logged (`OQ-03`). |
| `T-SYNC-04` | Failed & Suspicious Feeds | Network error, malformed XML, partial feed, or `< 80%` count drop (`SUSPICIOUS_COUNT`) preserves 100% of existing catalog, prices, availability, manual overrides, and never marks absent items `out_of_stock` or deleted (`OQ-04`, `AC-E`). |
| `T-SYNC-05` | Manual Override Preservation | Sync preserves `manual_category_id` (`AC-H`), `manual_branch_prices` (`AC-B`), and `shopping_list_items` snapshots (`AC-C`). |
| `T-SYNC-06` | Concurrency Lock & Crash Recovery | Concurrent `POST /sync/runs` returns `409 SYNC_ALREADY_RUNNING`; startup `lifespan` marks orphaned `RUNNING` rows `FAILED`. |
| `T-SYNC-07` | OQ-13 Authorization Guard | Live mode with `GO_LIVE_SYNC_AUTHORIZED=False` returns `403 SOURCE_USAGE_NOT_AUTHORIZED` with zero outbound HTTP calls. |

---

## 4. Price History & Retention Tests (`PRICE-*`)

| Test ID | Scope | Verification Assertion |
| --- | --- | --- |
| `T-PRICE-01` | Initial, Change & Unchanged Events | First valid price creates `'initial'` event; changed price creates `'change'` event and updates `price_changed_at`; unchanged price updates only `price_observed_at` (`AC-D`, `OQ-12`). |
| `T-PRICE-02` | 12-Month Retention Cutoff | History rows `< cutoff_utc` are hidden by query and pruned by Tx 3 / maintenance endpoint; rows `>= cutoff_utc` survive; leap-year Feb 29 clamps cleanly to Feb 28 (`OQ-06`). |
| `T-PRICE-03` | Non-Destructive Retention | Cleanup never deletes `products.reference_price_vnd`, `manual_branch_prices`, or `shopping_list_items` snapshots (`OQ-06`). |
| `T-PRICE-04` | Staleness Indicators | Reference price >7 days sets `is_reference_price_stale=true` (`OQ-12`); manual price >30 days sets `is_manual_price_stale=true` without expiring (`OQ-05`). |

---

## 5. Shopping Planner & API Contract Tests (`SHOP-*`, `API-*`)

| Test ID | Scope | Verification Assertion |
| --- | --- | --- |
| `T-SHOP-01` | Add, Duplicate Merge & Manual Items | Adding existing catalog item increments `quantity_scaled`, preserves manually edited price, returns `merged_existing=true`; manual items create separate lines (`OQ-08`). |
| `T-SHOP-02` | Fixed-Point Math & VND Rounding | `0.125 × 10005 -> 1251 VND` (half-up); `"0.1234"` and packaged `"1.5"` rejected with `422 INVALID_QUANTITY` (`OQ-07`). |
| `T-SHOP-03` | Unknown Prices & Checklist Total | Unknown-price item sets `is_estimated_total_complete=false`, `unknown_price_item_count=1`; checking items never reduces `known_estimated_subtotal_vnd` (`AC-F`, `AC-G`). |
| `T-SHOP-04` | Price Refresh Preview & Stale Conflict | Preview skips manually edited items by default (`OQ-10`); modifying catalog price between preview and apply returns `409 PRICE_REFRESH_CONFLICT`. |
| `T-SHOP-05` | Completion Guard & Immutability | Completing with unchecked items requires `confirm_unchecked=true` (else `409 UNCHECKED_ITEMS_CONFIRMATION_REQUIRED`, `OQ-09`); subsequent mutations return `409 SHOPPING_LIST_COMPLETED`. |
| `T-API-01` | OpenAPI Contract & Error Codes | All 38 endpoints match `openapi.yaml` schemas, HTTP status codes, pagination bounds (`max 100`), and standard `{ "error": { "code", "message", "details" } }` format. |

---

## 6. Performance Test Plan (`NFR-01`–`NFR-03`)

> **Status:** Design target verification plan only — **no benchmark measurements have been run in Phase 04**.

- **Targets:** `1–5` concurrent users (`NFR-01`), up to `100,000` catalog products (`NFR-02`), P95 backend search response `< 100 ms` (`NFR-03`).
- **Fixture Generation:** Deterministic Python generator scaling realistic Vietnamese grocery distributions (matching GO!'s 28 category proportions, dairy milk cartons, brands, and random 13-digit barcodes) at `12,000` and `100,000` rows.
- **Representative Workload (500 queries):** 30% FTS5 Vietnamese queries (accented + unaccented), 30% category + packaging + sugar_level filters, 20% unit-price sorted queries (`VND/L`, `VND/kg`), 10% exact barcode lookups, 10% concurrent shopping list writes (`5` async workers).
- **Methodology & Reporting:** Run `ANALYZE`, record hardware/OS/Python/SQLite version, report both **cold-cache** (first pass) and **warm-cache** P50/P95/P99 latencies, verify zero `SQLITE_BUSY` errors, and archive `EXPLAIN QUERY PLAN` outputs.
- **Acceptance Condition:** Warm-cache P95 `< 100 ms` at `100,000` products with `0` lock errors under `5` concurrent sessions.
