# ADR-007: Opportunistic 12-Month Reference Price History Retention Cleanup

- **ID:** `ADR-007`
- **Status:** **Accepted** *(implements Approved `BD-04`, `BD-05`, `OQ-06`, `TQ-02`, `TQ-03`)*
- **Related Requirements:** `BD-04`, `BD-05`, `OQ-06`, `FR-06-05`, `FR-06-06`, `BR-PRICE-11`

## Context
`OQ-06` requires retaining reference price history for **12 months** (not indefinitely) while never deleting current reference prices, manual branch prices, shopping list price snapshots, or completed lists. `BD-04` prohibits cron jobs or scheduled background workers.

## Considered Alternatives
1. **Cron job / APScheduler:** Explicitly prohibited by `BD-04` and stack rules.
2. **Logical filtering only (never physically delete):** Violates `OQ-06` requirement not to retain history indefinitely.
3. **Logical 12-month query filter + opportunistic post-sync physical cleanup (Tx 3) + optional manual maintenance endpoint *(Proposed)*:** Zero schedulers, immediate logical compliance, safe isolated physical pruning.

## Proposed Decision
- **Logical Cutoff:** `GET /api/v1/products/{id}/price-history` always filters `observed_at >= cutoff_utc`, where `cutoff_utc` is exactly **12 calendar months** prior to `now_utc` (clamping Feb 29 -> Feb 28 in non-leap years).
- **Physical Cleanup:** Execute `DELETE FROM product_price_history WHERE observed_at < :cutoff_utc` inside an isolated transaction (Tx 3) after each successful manual sync, and also expose `POST /api/v1/maintenance/price-history-cleanup` for on-demand pruning.
- **Failure Isolation:** Cleanup failures roll back Tx 3 only, record `sync_runs.retention_status = 'FAILED'`, and never affect committed catalog data.

## Rationale
Honors both `OQ-06` (12-month retention) and `BD-04` (no schedulers) with zero risk to catalog sync commits or current/manual/snapshot prices.

## Consequences
- Physical table size only shrinks when manual sync or maintenance cleanup runs, while API responses always strictly respect the 12-month logical window.
