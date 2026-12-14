# ADR-005: Feed Completeness & Anomaly Assessment Strategy

- **ID:** `ADR-005`
- **Status:** **Accepted** *(implements Approved `OQ-04`, `TQ-07`, `TQ-13`)*
- **Related Requirements:** `OQ-04`, `FR-01-01`, `FR-08-03`, `FR-08-05`, `FR-08-12`, `BR-SYNC-06`, `BR-SYNC-12`, `AC-E`

## Context
`OQ-04` replaced the Phase 03 assumption that a valid XML feed with `>= 80%` of the prior count proves completeness. The 80% threshold is an anomaly warning only; missing products must never be hard-deleted or inferred `out_of_stock` solely from disappearance.

## Considered Alternatives
1. **Single `status` enum (`SUCCESS` / `PARTIAL` / `FAILED`):** Conflates execution outcome with feed quality assessment.
2. **Separate `execution_status` and `feed_quality` columns on `sync_runs`, plus `last_seen_at` & `lifecycle_status` on `products` *(Proposed)*:** Clearly distinguishes transport/parse success from anomaly warnings.

## Proposed Decision
- Track `execution_status` (`RUNNING`, `SUCCESS`, `SUCCESS_WITH_WARNINGS`, `FAILED`) independently from `feed_quality` (`UNASSESSED`, `VALID`, `SUSPICIOUS_COUNT`, `INVALID`).
- Compare `unique_product_count` against `baseline_unique_count` from the latest prior `VALID` sync run (not total accumulated catalog rows). On first run (`baseline_unique_count IS NULL`), skip the 80% check.
- When `feed_quality == 'SUSPICIOUS_COUNT'` (`< 80%`), record warning (`execution_status = 'SUCCESS_WITH_WARNINGS'`), perform **Non-destructive Upsert** (`TQ-13`) of valid non-conflicting records, preserve missing products and their `last_seen_at`, never deactivate missing products, and never replace the trusted completeness baseline.
- Track `products.last_seen_at` and use the two-state `lifecycle_status` (`ACTIVE` / `INACTIVE`, `TQ-07`), independent of stock availability, price freshness, and feed visibility.

## Rationale
Eliminates destructive catalog wipeouts from partial upstream feeds while preserving honest data-quality diagnostics.

## Consequences
- `missing_product_count` is reported on `sync_runs` as an informational counter without destructively altering absent products.
