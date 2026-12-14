# ADR-009: In-Process Async Manual Synchronization Execution Model

- **ID:** `ADR-009`
- **Status:** **Accepted** *(implements Approved `BD-04`, `TQ-11`, `TQ-12`)*
- **Related Requirements:** `BD-04`, `FR-08-01`, `FR-08-09`, `FR-08-10`, `BR-SYNC-01`–`03`, `NFR-05`

## Context
A full GO! Vietnam manual sync downloads ~26 MB of XML/JSON and normalizes ~12,000 products (~5–15 seconds). `FR-08-09` requires displaying step-by-step live sync progress on `SCR-07`, while `BD-04` and stack rules forbid Celery, Redis, or scheduled job queues.

## Considered Alternatives
1. **Fully synchronous `POST /api/v1/sync/runs` (`200 OK` after completion):** Simple, but blocks the HTTP request for 10–30+ seconds, risks Nginx proxy timeouts, and cannot display step-by-step live progress (`FR-08-09`).
2. **Distributed job queue (Celery / Redis):** Explicitly excluded by `AGENTS.md`.
3. **In-process FastAPI `BackgroundTasks` returning `202 Accepted` + client polling `GET /api/v1/sync/runs/{run_id}` *(Proposed)*:** Zero extra infrastructure, immediate lock feedback (`409`), clean live progress display.

## Proposed Decision
- `POST /api/v1/sync/runs` synchronously verifies the `OQ-13` authorization guard (`403`) and acquires the DB single-flight lock (`Tx 1`, returning `409` if already running), then dispatches the fetch/normalize/commit pipeline via FastAPI `BackgroundTasks` (running sync I/O in a worker thread) and returns `202 Accepted`.
- `SCR-07` polls `GET /api/v1/sync/runs/{run_id}` every 2 seconds while `execution_status == 'RUNNING'`.
- Process restarts automatically mark any orphaned `RUNNING` row `FAILED` (`SYNC_INTERRUPTED_ON_RESTART`) during FastAPI `lifespan` startup (`ADR-001`).

## Rationale
Meets `FR-08-09` live progress requirements without introducing any external queue or scheduler while keeping single-server deployment simple.

## Consequences
- If the backend container restarts mid-sync, the in-progress run is aborted cleanly (non-destructively, since Tx 2 has not committed) and marked `FAILED` on restart so the user can manually re-trigger it.
