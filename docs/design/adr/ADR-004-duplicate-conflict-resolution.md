# ADR-004: Row-Order-Independent Duplicate Source Conflict Resolution

- **ID:** `ADR-004`
- **Status:** **Accepted** *(implements Approved `OQ-03`)*
- **Related Requirements:** `OQ-03`, `FR-08-06`, `FR-08-08`, `FR-08-10`, `BR-SYNC-13`, `AC-J`

## Context
Phase 02 verified 995 duplicate `g:id` rows in GO!'s `/shopping-feed.xml`. `OQ-03` explicitly rejected first-seen ordering and requires deterministic, XML row-order-independent deduplication, non-conflicting field merging, preservation of prior valid values on conflict, `Unknown` (`null`) for new conflicting products, conflict logging, and zero false price history events.

## Considered Alternatives
1. **First-seen / last-seen row order:** Prohibited by `OQ-03`.
2. **Abort entire sync on any single-product duplicate conflict:** Too brittle for a 12,000-item external feed.
3. **Set-based per-field reduction + `sync_conflicts` audit table *(Proposed)*:** Groups rows by `source_product_id` and reduces each field over the set of distinct non-null values.

## Proposed Decision
- Perform set-based duplicate reduction in memory before normalization: `|distinct values| == 1` merges cleanly; `|distinct values| > 1` logs a sorted JSON array in `sync_conflicts`, preserves existing DB value if present, or assigns `NULL` (`Unknown`) for new products' `reference_price_vnd` without creating a `product_price_history` entry.

## Rationale
Mathematically commutative and associative, guaranteeing identical database state regardless of XML row ordering while keeping conflicts visible for inspection via `GET /api/v1/sync/runs/{run_id}/conflicts`.

## Consequences
- Requires loading existing product snapshots for observed `source_product_id`s before reduction (fast single indexed lookup for ~12k IDs).
- A brand-new product with conflicting prices enters the catalog with `reference_price_vnd = NULL` until a subsequent clean feed resolves it.
