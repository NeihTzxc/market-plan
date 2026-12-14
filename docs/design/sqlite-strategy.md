# SQLite Design & Operations Strategy – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Existing Implementation Reference:** [backend/app/database/session.py](../../backend/app/database/session.py), [docker-compose.yml](../../docker-compose.yml)  
**Related Requirements:** `NFR-01`, `NFR-04`, `NFR-05`, `NFR-08`, `NFR-11`, `BR-SYNC-03`, `BR-SYNC-05`

---

## 1. SQLite Connection & PRAGMA Configuration

Every SQLite connection opened by SQLAlchemy (`event.listens_for(db_engine, "connect")`) executes:

| PRAGMA | Setting | Verified Status in Repo | Rationale |
| --- | --- | --- | --- |
| `PRAGMA foreign_keys` | `ON` | **Already configured** (`session.py:42`) | Enforces all `FOREIGN KEY` constraints (`ON DELETE RESTRICT`, `CASCADE`, `SET NULL`). SQLite defaults to `OFF` per connection without this hook. |
| `PRAGMA busy_timeout` | `5000` (5,000 ms) | **Already configured** (`session.py:43`) | Allows brief concurrent writers (e.g., checklist toggle during a short sync commit) to wait gracefully instead of immediately raising `SQLITE_BUSY`. |
| `PRAGMA journal_mode` | `WAL` (file-backed DBs only) | **Already configured** (`session.py:45`) | Allows concurrent readers (catalog search, shopping list reads) while a single writer commits without blocking reads. |
| `PRAGMA synchronous` | `NORMAL` *(Proposed addition in Phase 05)* | Default `FULL` currently | Safe with `WAL` mode (durable against process crashes, faster sync batch commits, reduces fsync stalls). |
| `PRAGMA temp_store` | `MEMORY` *(Proposed addition in Phase 05)* | Default currently | Keeps temporary B-trees for `ORDER BY` unit-price sorting and CTEs in RAM. |

---

## 2. Connection & SQLAlchemy Session Lifecycle

- **Engine Configuration:** `create_engine(resolved_database_url, connect_args={"check_same_thread": False, "timeout": 5}, future=True)`.
- **Session Factory:** `SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)`.
- **Request Scope (`get_db`):** Yields one `Session` per HTTP request and closes it deterministically in `finally`.
- **Write Transaction Acquisition (`BEGIN IMMEDIATE`):** For write-heavy or read-modify-write endpoints (shopping item quantity increment, sync lock acquisition, sync commit), SQLite's default deferred transaction (`BEGIN DEFERRED`) can cause `SQLITE_BUSY` deadlocks when two connections upgrade from read to write simultaneously. Phase 05 write transactions that perform read-modify-write should use `BEGIN IMMEDIATE` (via `session.connection(execution_options=...)` or explicit `BEGIN IMMEDIATE` helper) so `busy_timeout=5000` cleanly serializes writers.

---

## 3. Single-Writer Analysis by Workload

SQLite permits unlimited concurrent readers in WAL mode and **one active writer at a time**. For MarketPlan's personal scale (`1–5` concurrent devices, `NFR-01`):

| Operation | Write Frequency | Typical Write Lock Duration | Contention Risk & Mitigation |
| --- | --- | --- | --- |
| **Product Synchronization** | Manual, infrequent (`BD-04`) | Fetch/parse/normalize: **0 ms DB lock** (runs outside transaction). Commit of ~12,000 products + FTS5: ~0.5–2.0 s. | Never hold write transaction during HTTPX requests. Commit in a single short atomic transaction (Tx 2) so concurrent reads continue uninterrupted via WAL. |
| **Shopping List Modifications** | Interactive bursts in-store | `< 5 ms` per item toggle/qty update | Absorbed transparently by `busy_timeout=5000` even if a manual sync is committing simultaneously. |
| **Manual Price Updates** | Rare single-row upsert | `< 5 ms` | Negligible contention. |
| **Category Corrections** | Rare single-row update + 1 FTS5 row | `< 5 ms` | Negligible contention. |
| **12-Month Price History Cleanup** | Opportunistic post-sync (Tx 3) | `< 50 ms` (indexed `observed_at` range delete) | Runs in an isolated transaction after sync commit; if busy or failed, logged as `retention_status = 'FAILED'` without rolling back catalog sync. |

---

## 4. Minimal Synchronization Locking & Crash Recovery

**No Redis or external lock manager is introduced.** Synchronization concurrency is prevented using a **database-enforced single-flight lock**:

1. **Partial Unique Index on `sync_runs`:**
   ```sql
   CREATE UNIQUE INDEX uq_sync_runs_one_running_per_provider
   ON sync_runs (provider_id)
   WHERE execution_status = 'RUNNING';
   ```
2. **Acquisition (Tx 1):** Inside a `BEGIN IMMEDIATE` transaction, `SyncService` attempts to insert a `sync_runs` row with `execution_status = 'RUNNING'`. If an active `RUNNING` row already exists for that provider, SQLite raises `IntegrityError`, which maps cleanly to HTTP **`409 Conflict`** (`SYNC_ALREADY_RUNNING`).
3. **Crash / Abandoned Run Recovery:**
   - **On Application Startup (`lifespan`):** Because MarketPlan runs as a single backend process (`NFR-05`), any `sync_runs` row left in `execution_status = 'RUNNING'` when the process starts was necessarily interrupted by a crash/restart. Startup marks such rows `FAILED` with `error_code = 'SYNC_INTERRUPTED_ON_RESTART'` and `completed_at = now_utc`, freeing the partial unique index automatically.
   - **Stale Lock Guard (Runtime Safety Net):** If a `RUNNING` row's `started_at` exceeds `SYNC_STALE_LOCK_TIMEOUT_SECONDS` (default 1,800s / 30 min) and no in-process task holds it, the service marks it `FAILED` (`SYNC_LOCK_EXPIRED`) before rejecting or retrying.

---

## 5. Persistence, Docker Volumes, Backup & Integrity Checks

### File Persistence & Docker Volume
- Local development: `./data/marketplan.db` (resolved relative to repo root via `settings.resolved_database_url`).
- Docker Compose ([docker-compose.yml](../../docker-compose.yml)): bind-mounts `./data:/data` with `DATABASE_URL=sqlite:////data/marketplan.db`.
- **WAL Sidecar Files:** In WAL mode, SQLite creates `marketplan.db-wal` and `marketplan.db-shm` in the same `/data` directory. All three files reside on the same local bind-mounted filesystem (never mount SQLite over NFS/SMB).

### Consistent Online Backup & Restore (`NFR-11`)
- **Never** copy `marketplan.db` with plain `cp` while the container is running (risks splitting WAL state and producing a corrupt backup).
- **Approved Backup Procedure:** Use SQLite's online backup API, which safely handles live WAL checkpoints:
  ```bash
  sqlite3 ./data/marketplan.db ".backup './data/backups/marketplan-$(date -u +%Y%m%dT%H%M%SZ).db'"
  ```
  (Or equivalently Python `sqlite3.Connection.backup()`.)
- **Restore Procedure:** Stop the backend (`make down`), verify backup integrity (`sqlite3 backup.db "PRAGMA integrity_check;"`), remove old `marketplan.db`, `marketplan.db-wal`, `marketplan.db-shm`, copy the verified backup to `./data/marketplan.db`, and start the stack (`make up`).

### Integrity Checks
- Periodic / pre-migration / post-restore checks:
  - `PRAGMA integrity_check;` (must return `ok`).
  - `PRAGMA foreign_key_check;` (must return 0 rows).
  - `INSERT INTO products_fts(products_fts) VALUES('integrity-check');` (verifies FTS5 index consistency).
