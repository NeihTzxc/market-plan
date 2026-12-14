# ADR-003: Self-Referencing Category Hierarchy & Independent Auto/Manual Classification

- **ID:** `ADR-003`
- **Status:** **Accepted** *(implements Approved `BD-03`, `OQ-01`, `OQ-02`)*
- **Related Requirements:** `BD-03`, `OQ-01`, `OQ-02`, `FR-04-01`, `FR-04-04`, `FR-04-06`, `BR-CAT-03`, `BR-CAT-06`, `AC-H`

## Context
`OQ-01` requires an initial 2-level taxonomy with self-referencing `parent_id` supporting deeper levels and circular-relationship prevention (without Nested Set or Closure Table). `OQ-02` requires permanent manual precedence, explicit Reset to Auto, and independent storage of automatic and manual classifications.

## Considered Alternatives
1. **Single `category_id` + `is_manual` boolean:** Loses the automatic classification value once overridden, forcing re-normalization on Reset to Auto.
2. **Two columns (`auto_category_id`, `manual_category_id`) + SQLite `GENERATED ALWAYS AS ... STORED` `effective_category_id`:** SQLite disallows `FOREIGN KEY` constraints on generated columns and complicates Alembic batch migrations.
3. **Three FK columns (`auto_category_id`, `manual_category_id`, `effective_category_id`) with DB `CHECK (effective_category_id = COALESCE(manual_category_id, auto_category_id))` *(Proposed)*:** Full FK integrity, direct B-tree index on `effective_category_id`, instant Reset to Auto.

## Proposed Decision
- Use nullable self-referencing `categories.parent_id` with DB `CHECK (parent_id IS NULL OR parent_id != id)` and recursive-CTE cycle validation in `CategoryService` (`INVALID_CATEGORY_HIERARCHY`).
- Store `auto_category_id`, `manual_category_id`, and `effective_category_id` on `products` with `CHECK (effective_category_id = COALESCE(manual_category_id, auto_category_id))` and composite index `(effective_category_id, package_type, lifecycle_status)`.

## Rationale
Guarantees database-level consistency, O(1) Reset to Auto (`manual_category_id = NULL`), zero sync interference with manual overrides, and fast descendant filtering via recursive CTE over a small (<100-row) `categories` table.

## Consequences
- Application services updating either `auto_category_id` or `manual_category_id` must set `effective_category_id` in the same statement (enforced by DB `CHECK` constraint so drift is impossible).
