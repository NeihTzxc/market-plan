# Resolved Technical Questions – Technical Design Baseline v1.2

**Phase:** Phase 04 Approved → Phase 05 Database Implementation & Provider Foundation  
**Status:** **All 16 Technical Questions (`TQ-01`–`TQ-16`) Approved by Product Owner**  
**Scope:** Approved technical design decisions strictly within `BD-01`–`BD-07` and `OQ-01`–`OQ-13`.

---

## Summary Table (`TQ-01`–`TQ-16` – Approved)

| ID | Topic | Approved Decision | Status |
| --- | --- | --- | --- |
| **TQ-01** | Product attribute storage strategy | **Minimal Hybrid** (typed columns on `products` + nullable `extra_attributes_json`, no EAV, no duplication) | **Approved** |
| **TQ-02** | Price history 12-month cleanup mechanism | **Query Filter + Post-sync Cleanup + Manual Cleanup** (separate transaction; failure never rolls back sync; no schedulers) | **Approved** |
| **TQ-03** | Twelve-month retention cutoff semantics | **Twelve calendar months** in UTC (invalid target dates clamped to last valid day of target month) | **Approved** |
| **TQ-04** | Monetary VND rounding policy | **`ROUND_HALF_UP`** integer arithmetic: `(quantity_scaled * unit_price + 500) // 1000` per line before list total | **Approved** |
| **TQ-05** | Fixed-point quantity API representation | **Decimal String** in requests; fixed-point integer `quantity_scaled` (scale 1000) in DB & responses; reject >3 decimals | **Approved** |
| **TQ-06** | Unit-price sorting precision | **Calculate accurately and round only for display**; deterministic secondary sort; Unknown when measurements missing | **Approved** |
| **TQ-07** | Product lifecycle states | **`ACTIVE` / `INACTIVE`** (independent of stock/freshness/visibility; missing items never auto-deleted or deactivated; preserve `last_seen_at`) | **Approved** |
| **TQ-08** | Duplicate shopping item collected-status behavior | **Reset collected status** (`is_collected = false`) when quantity increases; no `collected_quantity` in V1.0 | **Approved** |
| **TQ-09** | Shopping list branch change behavior | **`DRAFT` only** (preserve manual item overrides; require price preview; validate provider compatibility) | **Approved** |
| **TQ-10** | Shopping list price refresh conflict prevention | **Recalculate & Compare** inside the same transaction; reject stale confirmation (`409 PRICE_REFRESH_CONFLICT`) | **Approved** |
| **TQ-11** | Manual synchronization execution model | **In-process Background Operation** (single worker, `202 Accepted`, DB lock, off async event loop, no Redis/Celery) | **Approved** |
| **TQ-12** | Synchronization lock recovery after crash | **Startup Recovery** (recover interrupted `RUNNING` runs on restart; never auto-retry; single-worker assumption) | **Approved** |
| **TQ-13** | Suspicious feed commit behavior (`< 80%`) | **Non-destructive Upsert** (reject invalid/empty feeds; upsert valid non-conflicting records; preserve missing items & trusted baseline) | **Approved** |
| **TQ-14** | FTS5 content synchronization strategy | **Content-storing FTS5 + Service Managed** (same transaction as product writes; supports rebuild & Vietnamese `đ -> d` folding) | **Approved** |
| **TQ-15** | Personal settings persistence | **Singleton Database Table** (`app_settings` with DB-enforced `id = 1`; typed columns; no localStorage authority) | **Approved** |
| **TQ-16** | Synchronization & conflict log retention | **No Automatic Cleanup** (preserve history/conflicts; never store full raw payloads or credentials/headers) | **Approved** |

---

## Detailed Technical Questions

### TQ-01: Exact Product Attribute Storage Strategy (`ADR-002`)
- **Description:** Confirm whether to use Minimal Hybrid (typed columns on `products` + nullable `extra_attributes_json`, omitting `product_attributes` EAV table) vs. typed columns only vs. EAV.
- **Options:** (A) Minimal Hybrid *(Recommended)*; (B) Typed columns only; (C) Separate EAV table.
- **Rationale:** Native B-tree indexing and strict SQLite `CHECK` constraints for all V1.0 facets with zero EAV join overhead.
- **Impact:** Business: faster attribute filtering (`NFR-03`). Technical: determines `0001` migration columns. **Blocks Phase 05:** Yes.

### TQ-02: Price History 12-Month Cleanup Mechanism (`ADR-007`)
- **Description:** Confirm opportunistic post-sync Tx 3 cleanup + optional `POST /maintenance/price-history-cleanup` endpoint (no cron/schedulers per `BD-04`).
- **Options:** (A) Opportunistic post-sync Tx 3 + maintenance endpoint *(Recommended)*; (B) Maintenance endpoint only.
- **Rationale:** Keeps SQLite lean automatically on normal manual sync usage without introducing scheduled workers.
- **Impact:** Business: zero extra user effort. Technical: isolated Tx 3 in `SyncService`. **Blocks Phase 05:** Yes.

### TQ-03: Twelve-Month Cutoff Semantics (`ADR-007`)
- **Description:** Confirm 12 calendar months in UTC (Feb 29 clamped to Feb 28) vs. fixed 365 days vs. `Asia/Ho_Chi_Minh` local midnight.
- **Options:** (A) 12 calendar months in UTC *(Recommended)*; (B) Fixed 365 days in UTC.
- **Rationale:** Matches natural calendar months and lexicographic UTC timestamp storage. **Blocks Phase 05:** No.

### TQ-04: Monetary VND Rounding Policy (`ADR-006`)
- **Description:** Confirm deterministic integer `ROUND_HALF_UP` (`(quantity_scaled * price + 500) // 1000`) vs. banker's rounding (`ROUND_HALF_EVEN`) or ceiling.
- **Options:** (A) Integer `ROUND_HALF_UP` *(Recommended)*; (B) `ROUND_HALF_EVEN`.
- **Rationale:** Standard Vietnamese retail mental model and 100% integer arithmetic. **Blocks Phase 05:** Yes.

### TQ-05: Quantity API Representation (`ADR-006`)
- **Description:** Confirm exact decimal string `quantity` in request/response + `quantity_scaled` integer in response vs. integer-only `quantity_scaled`.
- **Options:** (A) Decimal string + `quantity_scaled` in response *(Recommended)*; (B) `quantity_scaled` integer everywhere.
- **Rationale:** Lossless, prevents JS float drift, and easy to inspect/debug. **Blocks Phase 05:** Yes.

### TQ-06: Unit-Price Sorting Precision
- **Description:** Sort by exact unrounded SQL ratio while displaying integer-rounded VND/L or VND/kg.
- **Options:** (A) Unrounded SQL ratio for `ORDER BY`, integer for display *(Recommended)*; (B) Rounded integer for both.
- **Rationale:** Avoids artificial ties between close unit prices. **Blocks Phase 05:** No.

### TQ-07: Product Lifecycle States (`ADR-005`)
- **Description:** Confirm the three states (`active`, `missing_from_feed`, `inactive`) and whether transitioning `active -> missing_from_feed` requires explicit user confirmation or an explicit N-consecutive-syncs threshold.
- **Options:** (A) Keep `active` automatically and require explicit user confirmation (or future approved multi-run evidence) before marking `inactive` *(Recommended)*; (B) Auto-mark `missing_from_feed` after 3 consecutive `VALID` runs.
- **Rationale:** Strictly honors `OQ-04` ("only mark products inactive when sufficient evidence exists or the user explicitly confirms"). **Blocks Phase 05:** Yes.

### TQ-08: Duplicate Shopping Item Collected-Status Behavior (`OQ-08`)
- **Description:** When a user adds a catalog product that is already in the shopping list AND currently marked `is_collected = true`, should `is_collected` reset to `false` or remain `true`?
- **Options:** (A) Reset `is_collected = false` *(Recommended)*; (B) Preserve `is_collected = true`.
- **Rationale:** If a shopper adds another carton to an already-checked item, they still need to pick up the additional unit in-store. **Blocks Phase 05:** No.

### TQ-09: Shopping List Branch Change Behavior
- **Description:** When `PATCH /shopping-lists/{id}` changes `branch_id`, confirm keeping existing snapshots untouched (`BR-SHOP-01`) and letting the user invoke explicit Price Refresh if desired.
- **Options:** (A) Keep snapshots untouched; prompt optional Price Refresh *(Recommended)*; (B) Disallow branch changes once items exist.
- **Rationale:** Non-destructive and consistent with `BR-SHOP-01` and `OQ-10`. **Blocks Phase 05:** No.

### TQ-10: Shopping List Price Refresh Conflict Prevention (`ADR-010`)
- **Description:** Confirm stateless SHA-256 `preview_token` vs. server-side preview cache table.
- **Options:** (A) Stateless SHA-256 `preview_token` *(Recommended)*; (B) Temporary DB table.
- **Rationale:** Zero schema bloat and exact drift detection. **Blocks Phase 05:** No.

### TQ-11: Manual Synchronization Execution Model (`ADR-009`)
- **Description:** Confirm FastAPI in-process `BackgroundTasks` (`202 Accepted` + polling) vs. synchronous `POST /sync/runs` (`200 OK`).
- **Options:** (A) In-process `BackgroundTasks` + `202 Accepted` *(Recommended)*; (B) Synchronous blocking HTTP request.
- **Rationale:** Enables `FR-08-09` live step progress and avoids Nginx timeouts on 26 MB XML downloads without adding Celery/Redis. **Blocks Phase 05:** Yes.

### TQ-12: Synchronization Lock Recovery (`ADR-001`)
- **Description:** Confirm startup `lifespan` cleanup of orphaned `RUNNING` rows + 30-minute stale lock timeout.
- **Options:** (A) Startup cleanup + 30-minute timeout *(Recommended)*; (B) Manual unlock endpoint only.
- **Rationale:** Self-healing for a single-process self-hosted container. **Blocks Phase 05:** No.

### TQ-13: `SUSPICIOUS_COUNT` (`< 80%`) Write Behavior (`ADR-005`)
- **Description:** When a valid XML feed drops below 80% of the prior comparable `VALID` run (`SUSPICIOUS_COUNT`), should sync abort the entire catalog commit (strictest safety) or commit observed records while leaving absent products untouched?
- **Options:** (A) Abort catalog commit and record `SUCCESS_WITH_WARNINGS` / `FAILED` with `feed_quality='SUSPICIOUS_COUNT'` *(Recommended for maximum safety)*; (B) Commit observed records only while keeping absent products untouched.
- **Rationale:** `OQ-04` states suspicious feeds must not cause destructive catalog changes; aborting prevents partial upstream feed glitches from updating only half the catalog's prices while leaving the other half stale. **Blocks Phase 05:** Yes.

### TQ-14: FTS5 Content Synchronization Strategy (`ADR-008`)
- **Description:** Confirm content-storing `products_fts` updated in service transactions vs. external-content FTS5 + SQLite triggers.
- **Options:** (A) Content-storing `products_fts` updated in service transactions *(Recommended)*; (B) External-content + triggers.
- **Rationale:** Cleanly supports Python `đ/Đ -> d` folding, cross-table `categories.name` indexing, and synonym expansion without trigger fragility. **Blocks Phase 05:** Yes.

### TQ-15: Personal Settings Persistence
- **Description:** Confirm single-row `app_settings` table (`id=1`) vs. browser `localStorage` only.
- **Options:** (A) Single-row `app_settings` table in SQLite *(Recommended)*; (B) Frontend `localStorage` only.
- **Rationale:** Keeps default branch (`GO! Nha Trang`) and `show_remote_images=false` synchronized across desktop and mobile devices (`NFR-01`). **Blocks Phase 05:** No.

### TQ-16: Synchronization & Conflict Log Retention
- **Description:** Confirm retaining `sync_runs` and `sync_conflicts` indefinitely in V1.0 until a future retention policy is approved.
- **Options:** (A) Retain indefinitely in V1.0 *(Recommended)*; (B) Prune after 12 months (requires new PO approval).
- **Rationale:** Honors Phase 04 rule not to invent unapproved auto-deletion policies; storage footprint is negligible. **Blocks Phase 05:** No.
