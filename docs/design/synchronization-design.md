# Synchronization & Transaction Design – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Related Requirements:** `BD-04`, `BD-05`, `OQ-03`, `OQ-04`, `OQ-06`, `OQ-12`, `OQ-13`, `FR-08-01`–`FR-08-12`, `BR-SYNC-01`–`BR-SYNC-13`, `AC-D`, `AC-E`, `AC-H`, `AC-J`  
**Related ADRs:** `ADR-004`, `ADR-005`, `ADR-007`, `ADR-009`, `ADR-011`

---

## 1. End-to-End Manual Synchronization Workflow

Synchronization is strictly **user-triggered** (`POST /api/v1/sync/runs`, `BD-04`) and uses **three discrete short SQLite transactions** so no write lock is ever held during external HTTPX requests or XML parsing.

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI (/sync/runs)
    participant Sync as SyncService
    participant DB as SQLite (WAL)
    participant Prov as ProviderAdapter

    User->>API: POST /api/v1/sync/runs {provider_code: "go_market"}
    API->>Sync: start_manual_sync("go_market")
    Sync->>Prov: check_authorization() [OQ-13 Guard]
    alt Unauthorized (Live Mode Disabled)
        Prov-->>API: 403 SOURCE_USAGE_NOT_AUTHORIZED
    end
    Sync->>DB: Tx 1 (BEGIN IMMEDIATE): INSERT sync_runs (RUNNING)
    alt Already RUNNING
        DB-->>API: IntegrityError -> 409 SYNC_ALREADY_RUNNING
    end
    API-->>User: 202 Accepted (sync_run id, status=RUNNING)

    Note over Sync,Prov: Out-of-Transaction Fetch & Normalize (Zero DB Write Lock)
    Sync->>Prov: fetch_all() [branches, shopping-feed.xml, local-inventory.xml]
    Sync->>Sync: Validate XML/JSON, deduplicate & resolve conflicts (OQ-03)
    Sync->>Sync: Assess feed quality vs 80% warning baseline (OQ-04)
    Sync->>Sync: Run deterministic normalization & auto-classification

    Note over Sync,DB: Tx 2 (Single Atomic Catalog Commit)
    Sync->>DB: BEGIN IMMEDIATE
    Sync->>DB: Upsert branches, products (preserve manual_category_id), last_seen_at
    Sync->>DB: Insert product_price_history (initial/change only, no conflicts)
    Sync->>DB: Insert sync_conflicts
    Sync->>DB: Upsert products_fts
    Sync->>DB: Update sync_runs (SUCCESS or SUCCESS_WITH_WARNINGS)
    Sync->>DB: COMMIT

    Note over Sync,DB: Tx 3 (Isolated Opportunistic 12-Month Retention Cleanup - OQ-06)
    Sync->>DB: BEGIN IMMEDIATE
    Sync->>DB: DELETE FROM product_price_history WHERE observed_at < cutoff_utc
    Sync->>DB: Update sync_runs.retention_deleted_count & retention_status
    Sync->>DB: COMMIT
```

---

## 2. Transaction Boundaries & Failure Matrix

| Stage | Transaction | Failure Scenario | System Behavior & Guarantees |
| --- | --- | --- | --- |
| 1. Auth Guard | None | `GO_LIVE_SYNC_AUTHORIZED=False` in live mode | Immediate `403 SOURCE_USAGE_NOT_AUTHORIZED`; zero network traffic (`OQ-13`). |
| 2. Lock Acquire | **Tx 1** (`BEGIN IMMEDIATE`) | Concurrent sync request | Partial unique index raises `IntegrityError` -> `409 SYNC_ALREADY_RUNNING`. |
| 3. Fetch & Parse | **None** | Network timeout, HTTP `401`/`403`/`429`/`5xx`, invalid/truncated XML, empty feed | Catch error, run short Tx to update `sync_runs` (`execution_status='FAILED'`, `feed_quality='INVALID'`). **100% of existing catalog, prices, overrides, and lists untouched (`AC-E`).** |
| 4. Partial Feed | **None** | `shopping-feed.xml` succeeds but `local-inventory.xml` fails | Abort catalog commit; mark `FAILED` / `INVALID`; never mark products `out_of_stock`. |
| 5. Anomaly Check | **None** | Valid XML, but `unique_product_count < 0.80 * baseline_unique_count` | **80% is an anomaly warning threshold only (`OQ-04`, `TQ-13`).** Set `feed_quality='SUSPICIOUS_COUNT'`, `execution_status='SUCCESS_WITH_WARNINGS'`, `warning_count += 1`. **Non-destructive Upsert (`TQ-13`):** upsert valid non-conflicting records from the feed, preserve all existing missing products and their `last_seen_at`, never deactivate missing products, and **do not replace** the trusted completeness baseline (`baseline_unique_count` only draws from prior `VALID` runs). |
| 6. Conflict Reduction | **None** | Duplicate `g:id` rows with conflicting prices | Row-order-independent reduction (`OQ-03`): existing product keeps prior valid price; new product gets `reference_price_vnd=NULL`; logged to `sync_conflicts`; zero price history row created. |
| 7. Missing Products | **Tx 2** | Previously synced product absent from current feed | `last_seen_at` stays unchanged; product is **never** hard-deleted and **never** inferred `out_of_stock` (`OQ-04`). `missing_product_count` is counted for visibility only. |
| 8. Unchanged Prices | **Tx 2** | Observed price == existing `reference_price_vnd` | Updates `price_observed_at` and `last_seen_at`; leaves `price_changed_at` unchanged; inserts **zero** `product_price_history` rows (`BR-PRICE-06`, `OQ-12`). |
| 9. DB / FTS Write Fail | **Tx 2** | SQLite error or FTS5 write failure | Entire Tx 2 rolls back atomically; separate error Tx marks `sync_runs` `FAILED`. |
| 10. Retention Cleanup | **Tx 3** | Cleanup fails or times out | Tx 3 rolls back; Tx 2 catalog commit **remains committed**; `sync_runs.retention_status='FAILED'` is recorded (`OQ-06`). |
| 11. Process Restart | Startup `lifespan` | Backend crashed mid-sync | Startup marks any `RUNNING` row `FAILED` (`SYNC_INTERRUPTED_ON_RESTART`), releasing lock automatically. |

---

## 3. Comparable 80% Anomaly Baseline Definition (`OQ-04`)

- **Baseline Source:** `baseline_unique_count` is taken from the most recent prior `sync_runs` row for the same `provider_id` where `execution_status IN ('SUCCESS', 'SUCCESS_WITH_WARNINGS')` and `feed_quality = 'VALID'` — **never** from `COUNT(*) FROM products` (which accumulates historical/seasonal products over time and would cause false-positive warnings).
- **First-Run Behavior:** When no prior valid run exists (`baseline_unique_count IS NULL`), the 80% ratio check is skipped; the feed only needs to be syntactically valid and non-empty (`unique_product_count > 0`) to be assessed `VALID`.
- **Preservation Invariants:** Every sync run strictly preserves `manual_category_id` (`OQ-02`), `manual_branch_prices` (`BD-01`), `shopping_list_items` price snapshots (`BR-SHOP-06`), and `COMPLETED` shopping lists (`BR-SHOP-09`).
