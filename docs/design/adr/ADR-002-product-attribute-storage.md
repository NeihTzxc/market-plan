# ADR-002: Minimal Hybrid Product Attribute Storage

- **ID:** `ADR-002`
- **Status:** **Accepted** *(Approved `TQ-01`)*
- **Related Requirements:** `BD-03`, `FR-03-07`, `FR-03-08`, `FR-05-06`–`08`, `FR-05-14`, `BR-CAT-01`, `BR-SEARCH-01`, `NFR-03`

## Context
Products require structured filtering by packaging type, package quantity, unit/total volume and weight, brand, and category-specific attributes (e.g., `sugar_level`, `flavor`, `milk_processing` for dairy) within the `< 100 ms` P95 search target (`NFR-03`).

## Considered Alternatives
1. **Typed columns only:** Fast and strictly constrained, but any future minor category-specific attribute requires a schema migration.
2. **JSON attributes only:** Flexible, but hurts SQLite filtering/indexing and loses DB-level `CHECK` validation.
3. **Generic EAV (`product_attributes` table):** Complex multi-self-join queries, weak typing, high maintenance overhead unjustified for V1.0.
4. **Minimal Hybrid *(Proposed)*:** Typed columns on `products` for all V1.0 filterable attributes + one nullable `extra_attributes_json` column (`CHECK json_valid`) for rare future non-indexed attributes.

## Proposed Decision
Adopt the **Minimal Hybrid** strategy on `products` and omit a separate `product_attributes` EAV table. Never duplicate authoritative values between typed columns and `extra_attributes_json`.

## Rationale
Delivers native B-tree indexing, strict SQLite `CHECK` constraints, and simple `WHERE` predicates for all V1.0 facets while preserving low-friction extensibility for rare future attributes.

## Consequences
- Adding a new *high-frequency indexed facet* in V1.1+ will require a standard Alembic batch migration to promote it to a typed column.
- `products` has ~35 well-documented columns, avoiding unnecessary joins on every catalog read.
