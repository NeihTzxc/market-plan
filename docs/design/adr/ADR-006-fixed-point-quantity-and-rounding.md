# ADR-006: Fixed-Point Quantity Serialization & Deterministic VND Rounding

- **ID:** `ADR-006`
- **Status:** **Accepted** *(implements Approved `OQ-07`, `TQ-04`, `TQ-05`, `TQ-06`)*
- **Related Requirements:** `OQ-07`, `FR-07-04`, `FR-07-05`, `FR-07-08`, `FR-07-13`, `BR-PRICE-01`, `BR-SHOP-04`, `BR-SHOP-12`

## Context
`OQ-07` mandates fixed-point integer storage (`quantity_scaled`, scale `1000`, up to 3 decimal places for weight-based items, whole selling units for packaged items), zero floating-point monetary arithmetic, and rejection of unsupported precision instead of silent truncation.

## Considered Alternatives
1. **JSON float for `quantity`:** Risk of IEEE-754 representation drift (`0.1 + 0.2 != 0.3`) and ambiguous precision validation.
2. **Raw `quantity_scaled` integer only in API:** Lossless, but unintuitive for API consumers and UI forms.
3. **Decimal string `quantity` in request/response + `quantity_scaled` integer in response, with exact integer `ROUND_HALF_UP` for VND line totals *(Proposed)*:** Lossless, human-readable, and strictly validatable.

## Proposed Decision
- Accept `quantity` as a decimal string (e.g., `"1"`, `"0.5"`, `"1.25"`, `"0.125"`) in API requests; parse via Python `Decimal`, reject >3 fractional digits or non-integer packaged quantities with `422 INVALID_QUANTITY`.
- Return both `quantity` (normalized decimal string) and `quantity_scaled` (exact integer) in API responses.
- Compute VND line totals strictly in integer arithmetic: `(quantity_scaled * estimated_unit_price_vnd + 500) // 1000` (deterministic `ROUND_HALF_UP`).
- Compute unit prices (`VND/unit`, `VND/L`, `VND/kg`) using `Decimal` rounded `ROUND_HALF_UP` to integer VND for display, while sorting on exact SQL numeric ratios.

## Rationale
Zero floating-point monetary drift, exact precision validation, and transparent integer arithmetic aligned with Vietnamese Dong retail pricing.

## Consequences
- Frontend TypeScript forms serialize quantities as decimal strings (e.g., `"0.5"`) rather than JS `number` floats when calling shopping list item endpoints.
