# ADR-010: Shopping List Price Snapshots & Stale Refresh Conflict Prevention

- **ID:** `ADR-010`
- **Status:** **Accepted** *(implements Approved `OQ-10`, `TQ-08`, `TQ-09`, `TQ-10`)*
- **Related Requirements:** `OQ-10`, `FR-07-07`, `FR-07-08`, `FR-07-14`, `BR-SHOP-05`, `BR-SHOP-06`, `BR-SHOP-07`, `AC-C`

## Context
`OQ-10` requires skipping manually edited shopping list item prices by default during explicit price refresh, displaying changes before applying, and preventing a stale preview from silently applying different prices if a sync or manual edit happened in between.

## Considered Alternatives
1. **Stateless apply without preview verification:** Risks silently applying newer prices that the user never saw in the preview dialog.
2. **Server-side temporary preview table:** Adds unnecessary cleanup complexity for a personal single-user app.
3. **Stateless deterministic SHA-256 `preview_token` computed from `(item_id, existing_price, proposed_price, proposed_source)` *(Proposed)*:** Zero extra tables, exact drift detection.

## Proposed Decision
- `POST /shopping-lists/{list_id}/price-refresh/preview` computes a SHA-256 `preview_token` over the canonical sorted list of catalog items' current snapshot prices and resolved target prices.
- `POST /shopping-lists/{list_id}/price-refresh/apply` recomputes the exact same token inside a `BEGIN IMMEDIATE` transaction; if it does not match `request.preview_token`, returns HTTP `409 Conflict` (`PRICE_REFRESH_CONFLICT`) instructing the UI to re-preview.
- Items with `is_price_manually_edited = 1` are marked `skipped_by_default = true` and only updated if explicitly listed in `include_item_ids`.
- Shopping list totals are computed dynamically from snapshotted item rows (never stored as redundant denormalized totals).

## Rationale
Guarantees zero silent price overwrites with minimal implementation footprint and zero temporary state tables.

## Consequences
- If a user triggers a manual sync or edits an item between previewing and clicking "Apply", they receive a clear `409` prompt to refresh the preview before confirming.
