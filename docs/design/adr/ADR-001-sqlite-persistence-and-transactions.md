# ADR-001: SQLite Persistence, WAL Transactions & Single-Flight Lock

- **ID:** `ADR-001`
- **Status:** **Accepted** *(builds on Phase 01 `NFR-04` and Approved `TQ-11`, `TQ-12`)*
- **Related Requirements:** `NFR-01`, `NFR-04`, `NFR-05`, `NFR-08`, `NFR-11`, `BR-SYNC-03`

## Context
MarketPlan serves 1–5 personal devices on a single server (`NFR-01`, `NFR-05`) with SQLite as the sole database (`NFR-04`). Manual catalog synchronization updates ~12,000 products (target up to 100,000) while users may simultaneously browse products or check off shopping list items.

## Considered Alternatives
1. **Default SQLite deferred transactions + in-memory Python `asyncio.Lock`:** Risks `SQLITE_BUSY` deadlocks on read-to-write upgrades and fails to persist lock visibility across restarts.
2. **External lock / queue (Redis):** Explicitly excluded by technology stack rules (`AGENTS.md`, `NFR-04`).
3. **WAL mode + `BEGIN IMMEDIATE` for write transactions + DB partial unique index single-flight lock *(Proposed)*:** Uses only SQLite primitives already verified in `backend/app/database/session.py`.

## Proposed Decision
- Keep `PRAGMA foreign_keys=ON`, `PRAGMA busy_timeout=5000`, and `PRAGMA journal_mode=WAL` (already implemented) and add `PRAGMA synchronous=NORMAL` and `PRAGMA temp_store=MEMORY` in Phase 05.
- Never hold a DB write transaction open during external HTTPX requests or XML parsing; commit sync mutations in a single short `BEGIN IMMEDIATE` transaction (Tx 2).
- Enforce single-flight manual sync concurrency using `CREATE UNIQUE INDEX uq_sync_runs_one_running ON sync_runs(provider_id) WHERE execution_status = 'RUNNING'`, with automatic startup `lifespan` recovery of orphaned `RUNNING` rows.

## Rationale
Eliminates external dependencies, prevents read blocking during sync, avoids deferred-upgrade deadlocks, and cleanly maps concurrent sync triggers to HTTP `409 SYNC_ALREADY_RUNNING`.

## Consequences
- Single-process backend deployment is assumed (matching `NFR-05`).
- Online backups must use `sqlite3 .backup` rather than raw file copy (`NFR-11`).
