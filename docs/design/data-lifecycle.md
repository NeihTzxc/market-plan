# Data Lifecycle & Retention Policy – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Related Requirements:** `BD-04`, `BD-05`, `OQ-04`, `OQ-05`, `OQ-06`, `OQ-09`, `OQ-12`, `BR-PRICE-11`, `BR-PRICE-12`, `BR-PRICE-13`, `BR-SHOP-09`, `BR-SYNC-06`, `NFR-11`  
**Related ADR:** `ADR-007`

---

## 1. Entity Lifecycle & Retention Matrix

> **Approval Boundary:** Only the **12-month reference price history retention (`OQ-06`)** is approved for automatic/opportunistic deletion. All other entities are retained indefinitely unless explicitly removed by the user or governed by a future PO-approved retention policy.

| Entity | Creation | Soft vs. Hard Delete | Retention Policy | Approval Status |
| --- | --- | --- | --- | --- |
| `providers` | Migration seed | Soft (`is_active=0`); `ON DELETE RESTRICT` | Indefinite | Approved |
| `branches` | Sync upsert | Soft (`is_active=0`); `ON DELETE RESTRICT` | Indefinite | Approved |
| `categories` | Migration seed / user | Soft (`is_active=0`); `ON DELETE RESTRICT`; `CAT-00` protected | Indefinite | Approved |
| `products` | Sync upsert | **Never hard-deleted** (`OQ-04`); `lifecycle_status` (`active`, `missing_from_feed`, `inactive`) | Indefinite (preserves history & list links) | Approved (`OQ-04`) |
| `manual_branch_prices` | User `PUT` | Hard delete only on explicit user `DELETE` | **Indefinite** (never auto-expired; 30-day stale badge per `OQ-05`) | Approved (`OQ-05`) |
| `products.reference_price_vnd` | Sync upsert | Never auto-deleted or invalidated by age | **Indefinite** (7-day stale badge per `OQ-12`) | Approved (`OQ-12`) |
| `product_price_history` | Sync (`initial`/`change`) | Physical prune of rows older than 12 months | **12 calendar months** (`OQ-06`) | **Approved (`OQ-06`)** *(cleanup mechanism proposed in `ADR-007`)* |
| `shopping_lists` | User `POST` | Hard delete allowed for `DRAFT`/`SHOPPING` only; `COMPLETED` immutable | **Indefinite** (completed lists preserved per `OQ-09`) | Approved (`OQ-09`) |
| `shopping_list_items` | User `POST` | Hard delete on `DRAFT`/`SHOPPING` item removal or active list deletion | Frozen forever when parent list is `COMPLETED` | Approved |
| `sync_runs` | Manual sync | Never auto-deleted in V1.0 | **Indefinite** *(PO approval required before adding auto-pruning — `TQ-16`)* | Proposed (`TQ-16`) |
| `sync_conflicts` | Manual sync | Cascades only if parent `sync_run` deleted | **Indefinite** *(PO approval required before adding auto-pruning — `TQ-16`)* | Proposed (`TQ-16`) |

---

## 2. Detailed 12-Month Reference Price History Retention (`OQ-06`)

### Logical Retention vs. Physical Cleanup Timing
- **Logical Retention (Query Boundary):** `GET /api/v1/products/{product_id}/price-history` **always** filters `WHERE observed_at >= cutoff_utc`, guaranteeing the API never exposes expired history even if the user has not run a manual sync for weeks.
- **Physical Cleanup Timing (Proposed in `ADR-007`):** Because `BD-04` prohibits cron jobs and scheduled workers:
  1. **Opportunistic Cleanup (Tx 3):** Runs automatically in an isolated short transaction immediately after every successful manual synchronization (`SUCCESS` or `SUCCESS_WITH_WARNINGS`).
  2. **Explicit Maintenance Endpoint:** `POST /api/v1/maintenance/price-history-cleanup` allows on-demand pruning without running a catalog sync.

### Calendar-Month Cutoff & Timezone Semantics (Proposed in `ADR-007`)
- **Cutoff Calculation:** Subtract **12 calendar months** from the current UTC timestamp (clamping Feb 29 -> Feb 28 in non-leap years, e.g., `2027-02-28T03:00:00Z` -> `2026-02-28T03:00:00Z`).
- **Timezone:** All `observed_at` values and `cutoff_utc` comparisons operate in **UTC** (lexicographically sortable ISO-8601 `Z` strings).
- **Cleanup Failure Handling:** Runs in isolated Tx 3; failure rolls back only Tx 3, sets `sync_runs.retention_status = 'FAILED'`, and never affects the committed catalog sync (Tx 2).

### Chart & UI Behavior When Older Records Are Pruned
- **Product unchanged for > 12 months:** `product_price_history` returns `events: []` within the 12-month window, while `current_reference_price_vnd` and `price_observed_at` / `price_changed_at` remain intact on `products`. The UI displays *"Giá tham khảo hiện tại: 407.000 ₫ — Không có biến động trong 12 tháng gần nhất"* and **never fabricates synthetic chart points** (`BD-05`).
- **Strict Non-Deletion Guarantees:** Retention cleanup touches **only** `product_price_history`. It never deletes or modifies `products.reference_price_vnd`, `manual_branch_prices`, `shopping_list_items`, or `COMPLETED` `shopping_lists`.

---

## 3. Backup & Recovery Implications (`NFR-11`)
- Point-in-time SQLite online backups (`sqlite3 .backup`) capture all 12 tables and `products_fts` atomically.
- Restoring a backup restores historical `manual_branch_prices`, `COMPLETED` shopping lists, and `product_price_history` as of the backup timestamp; any history rows older than 12 months at restore time are automatically hidden by the logical retention query filter until the next sync/maintenance cleanup.
