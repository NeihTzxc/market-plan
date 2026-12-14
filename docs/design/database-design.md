# Physical Database Design – MarketPlan V1.0

**Baseline Version:** 1.2 (Approved by Product Owner — `TQ-01`–`TQ-16` Resolved)  
**Database Engine:** SQLite 3 (WAL mode, `PRAGMA foreign_keys=ON`, FTS5)  
**ORM / Migrations:** SQLAlchemy 2.x + Alembic (`render_as_batch=True`)  
**Status:** **Approved Physical Schema** (Aligned with Approved Requirements Baseline v1.1 & Technical Decisions `TQ-01`–`TQ-16`)

---

## 1. Schema Inventory Overview

The V1.0 physical schema consists of **12 relational tables** and **1 FTS5 virtual table** (`products_fts`).

| # | Table Name | Domain | Primary Responsibility |
| --- | --- | --- | --- |
| 1 | `providers` | Provider | Registered supermarket providers (`go_market` in V1.0; extensible per `BD-07`). |
| 2 | `branches` | Provider | Physical supermarket branches per provider (45 GO! branches incl. GO! Nha Trang). |
| 3 | `categories` | Taxonomy | Self-referencing internal Vietnamese grocery taxonomy (`OQ-01`). |
| 4 | `source_category_mappings` | Taxonomy | Default mapping from provider source categories to internal categories (`FR-04-02`). |
| 5 | `products` | Catalog | Provider-scoped normalized products, typed packaging/dairy attributes, reference price & timestamps. |
| 6 | `product_price_history` | Pricing | Observed reference price events with 12-month retention (`BD-05`, `OQ-06`). |
| 7 | `manual_branch_prices` | Pricing | User-entered manual price overrides scoped to `(product_id, branch_id)` (`BD-01`, `OQ-05`). |
| 8 | `shopping_lists` | Shopping | Personal shopping lists (`DRAFT -> SHOPPING -> COMPLETED`) bound to one branch (`BD-06`). |
| 9 | `shopping_list_items` | Shopping | Catalog & manual line items with fixed-point `quantity_scaled` (`scale=1000`) and price snapshots (`OQ-07`–`OQ-10`). |
| 10 | `sync_runs` | Sync | Audit log of manual sync executions, feed quality assessments, counters, and retention results (`BD-04`, `OQ-04`). |
| 11 | `sync_conflicts` | Sync | Row-order-independent duplicate source conflict records for inspection (`OQ-03`). |
| 12 | `app_settings` | Settings | Single-row (`id=1`) personal preferences (default branch, remote image display toggle, default sort). |
| V1 | `products_fts` | Search | SQLite FTS5 virtual table for Vietnamese accented/unaccented multi-keyword product search. |

**Explicitly Excluded Tables (Per Approved Scope):** No tables for `users`, `roles`, `permissions`, `sessions`/`auth`, `budgets`, `payments`, `orders`, `deliveries`, `loyalty_programs`, `offline_sync_queue`, or `scheduled_jobs`.

---

## 2. Global Storage Conventions

1. **Primary Keys:** Auto-incrementing `INTEGER PRIMARY KEY` (SQLite `rowid` alias) for compact 64-bit integer joins, fast B-tree lookups, and clean FTS5 `rowid` mapping (`products.id == products_fts.rowid`).
2. **Monetary Values (VND):** Exact `INTEGER` (`>= 0`). Never `REAL`/`FLOAT`. Unknown prices are strictly `NULL` (never `0` or `-1`).
3. **Fixed-Point Quantities (`OQ-07`):** `INTEGER` column `quantity_scaled` with system-wide scale **1000** (`1 = 1000`, `0.5 kg = 500`, `1.25 kg = 1250`, `0.125 kg = 125`).
4. **Timestamps & Timezone:** Stored as ISO-8601 UTC strings with `Z` suffix (`YYYY-MM-DDTHH:MM:SS.ffffffZ` or `YYYY-MM-DDTHH:MM:SSZ`, `TEXT` in SQLite, `DateTime(timezone=True)` in SQLAlchemy). Lexicographically sortable in SQLite. Converted to `Asia/Ho_Chi_Minh` (`UTC+7`) at the frontend presentation layer (`NFR-14`).
5. **Booleans:** SQLite `INTEGER` with `CHECK (col IN (0, 1))`, mapped to SQLAlchemy `Boolean`.
6. **Unknown Values:** Always explicit `NULL` for unknown prices, measurements, barcodes, or optional metadata; explicit `'unknown'` enum string only where required for categorical filter exclusion (`package_type`, `sugar_level`, `reference_availability`, `normalization_confidence`). Never empty strings `""` for unknown values.

---

## 3. Domain Design Details & Rationale

### 3.1 Provider & Branch Design (`providers`, `branches`)
- `providers` stores stable provider codes (`code = 'go_market'`, `name = 'GO! Vietnam'`, `base_url = 'https://sieuthi-go.vn'`, `is_active = 1`).
- `branches` stores `(provider_id, source_branch_id)` uniquely (`storeID` = `18` for GO! Nha Trang) alongside `source_site_code` (`130`), `name`, `address`, `region_code`, `business_unit_code`, `open_time`, `close_time`, `latitude`, `longitude`, and `is_active`.
- **Reference Price Scope Representation (`BD-01`, `BR-PROV-02`):** Selecting a branch in `branches` **never** implies that `products.reference_price_vnd` is verified for that branch. `products.reference_price_scope` explicitly stores `'provider_default_feed'` and `products.reference_store_code` stores the raw unverified feed code (`'01907506819954310833'`) with no foreign key to `branches`.

### 3.2 Category Hierarchy & Manual Classification (`categories`, `source_category_mappings`)
- **Self-Referencing Hierarchy (`OQ-01`):** `categories.parent_id` is a nullable self-referencing FK (`REFERENCES categories(id) ON DELETE RESTRICT`). Initial seed data provides 2 levels (`CAT-01`–`CAT-13` + Level 2 children + `CAT-00 Chưa phân loại`), while supporting deeper levels without Nested Set or Closure Table overhead.
- **Circular Relationship Prevention:** Database `CHECK (parent_id IS NULL OR parent_id != id)` prevents direct self-parenting; the `categories` service walks the ancestor chain via a recursive CTE (`WITH RECURSIVE`) before every `PATCH /categories/{id}` parent change and rejects cycles with `INVALID_CATEGORY_HIERARCHY` (`422`).
- **Safe Category Lifecycle:** Categories referenced by `products.auto_category_id`, `products.manual_category_id`, `products.effective_category_id`, or `categories.parent_id` cannot be hard-deleted (`ON DELETE RESTRICT`). System fallback `CAT-00` (`is_system_fallback = 1`) cannot be deactivated or deleted.
- **Independent Auto & Manual Classification (`OQ-02`):** `products` stores three category FKs:
  - `auto_category_id` (`NOT NULL`, updated by deterministic normalization during sync; defaults to `CAT-00`).
  - `manual_category_id` (`NULL` unless manually overridden by the user; never modified by sync).
  - `effective_category_id` (`NOT NULL`, indexed, constrained by `CHECK (effective_category_id = COALESCE(manual_category_id, auto_category_id))`).
  - **Reset to Auto** simply sets `manual_category_id = NULL` and `effective_category_id = auto_category_id` in one atomic update.
  - **Why a maintained `effective_category_id` column instead of a SQLite `GENERATED ALWAYS AS ... STORED` column?** SQLite forbids `FOREIGN KEY` constraints on generated columns and Alembic batch table copies handle standard FK columns with `CHECK` constraints cleanly and predictably. Indexing `effective_category_id` keeps category + descendant filtering (`IN (...)`) fast without expression-index quirks.

### 3.3 Product Attribute Storage Strategy (Comparison & Selection)

We evaluated four strategies against MarketPlan's approved requirements (`FR-03-07`, `FR-03-08`, `FR-05-06`–`FR-05-08`, `FR-05-14`, `NFR-02`, `NFR-03`):

| Criterion | 1. Typed Columns Only | 2. JSON Attributes Only | 3. Generic EAV (`product_attributes`) | 4. Minimal Hybrid *(Selected)* |
| --- | --- | --- | --- | --- |
| **SQLite Compatibility** | Native | Requires `json_extract` | Native, join-heavy | Native for core facets + JSON for rare extras |
| **Filtering & Indexability** | Direct B-tree composite indexes | Slow unless expression-indexed per key | Requires multi-self-joins for multi-facet filters | Direct B-tree indexes on all V1.0 filterable attributes |
| **Data Validation** | Strict SQLite `CHECK` & types | Application-only | Weak (string-typed values) | Strict DB `CHECK` on all V1.0 attributes |
| **Query Complexity** | Simple `WHERE` predicates | Verbose JSON path expressions | Complex pivoted joins / subqueries | Simple `WHERE` predicates |
| **Category-Specific Extensibility** | Requires migration per new attribute | Zero migration | Zero migration | Rare future attributes fit in `extra_attributes_json` until proven filter-worthy |
| **Maintainability** | High | Medium | Low (over-engineered for V1.0) | **Highest** |

**Selected Decision (Proposed in `ADR-002`):** **Minimal Hybrid** — store all V1.0 core and dairy-filterable attributes as **typed columns directly on `products`** (`package_type`, `package_quantity`, `selling_unit`, `measurement_dimension`, `unit_volume_ml`, `unit_weight_g`, `total_volume_ml`, `total_weight_g`, `sugar_level`, `flavor`, `milk_processing`, `packaging_confidence`), and include a single nullable `extra_attributes_json` (`TEXT`, `CHECK (extra_attributes_json IS NULL OR json_valid(extra_attributes_json))`) for future non-indexed category-specific metadata. **No `product_attributes` EAV table is created**, and authoritative values are never duplicated between typed columns and JSON.

### 3.4 Product Data Provenance Distinction
On `products`, fields are explicitly partitioned by provenance:
- **Source values** (from GO! feed): `source_product_id`, `source_name`, `brand_raw`, `barcode`, `source_category_raw`, `source_url`, `source_image_url`, `description`, `reference_price_vnd`, `reference_store_code`, `reference_availability`.
- **Normalized values** (deterministic rules): `normalized_name`, `brand_normalized`, `package_type`, `package_quantity`, `selling_unit`, `measurement_dimension`, `unit_volume_ml`, `unit_weight_g`, `sugar_level`, `flavor`, `milk_processing`, `auto_category_id`, `normalization_confidence`.
- **Derived values** (computed from normalized values): `total_volume_ml`, `total_weight_g`. (Normalized unit prices `VND/unit`, `VND/L`, `VND/kg` are computed dynamically from the **effective branch price** so manual branch overrides immediately update unit prices without stale cached numbers.)
- **Manually corrected values**: `manual_category_id` (and branch prices in `manual_branch_prices`).
- **Unknown values**: `NULL` for numeric/optional fields (`reference_price_vnd`, `package_quantity`, `unit_volume_ml`, `unit_weight_g`, `total_volume_ml`, `total_weight_g`, `barcode`); `'unknown'` for categorical enums (`package_type`, `sugar_level`, `flavor`, `milk_processing`, `reference_availability`, `normalization_confidence`).

### 3.5 Price Management & 12-Month History (`products`, `manual_branch_prices`, `product_price_history`)
- **Three independent concepts:**
  1. `products.reference_price_vnd` (+ `price_observed_at`, `price_changed_at`, `reference_price_scope`, `reference_store_code`).
  2. `manual_branch_prices` (`UNIQUE(product_id, branch_id)`, `price_vnd`, `note`, `observed_at`, never auto-expired; 30-day stale indicator per `OQ-05`).
  3. `shopping_list_items.estimated_unit_price_vnd` (point-in-time snapshot, completely isolated from sync).
- **Price History (`product_price_history`):**
  - Uses explicit `event_type` (`'initial'` for first valid observed price on a product; `'change'` for subsequent actual reference price changes).
  - Never inserts rows when price is unchanged (`BR-PRICE-06`), never inserts from unresolved duplicate conflicts (`OQ-03`), never mixes manual branch prices (`BR-PRICE-05`).
  - **12-Month Retention (`OQ-06`, proposed in `ADR-007`):** Logical retention window is 12 calendar months back from current UTC timestamp; physical cleanup deletes `product_price_history WHERE observed_at < cutoff_utc` opportunistically after successful manual sync (in isolated Tx 3) or via explicit maintenance action. Never deletes `products.reference_price_vnd`, `manual_branch_prices`, or `shopping_list_items`.

### 3.6 Shopping Lists & Fixed-Point Items (`shopping_lists`, `shopping_list_items`)
- **Lifecycle (`DRAFT -> SHOPPING -> COMPLETED`):**
  - Allowed transitions: `DRAFT -> SHOPPING`, `SHOPPING -> DRAFT`, `DRAFT -> COMPLETED`, `SHOPPING -> COMPLETED`.
  - Disallowed transitions: `COMPLETED -> DRAFT`, `COMPLETED -> SHOPPING`, `COMPLETED -> COMPLETED` (all return `SHOPPING_LIST_COMPLETED` / `INVALID_STATE_TRANSITION`).
  - Once `COMPLETED`, all mutations to the list or its items are rejected with HTTP `409` (`SHOPPING_LIST_COMPLETED`).
- **Snapshot Fields on `shopping_list_items`:** `name_snapshot`, `selling_unit_snapshot`, `packaging_snapshot`, `estimated_unit_price_vnd`, `price_source`, `is_price_manually_edited` ensure historical lists remain 100% readable even if a source product later becomes `inactive` or `missing_from_feed`.
- **Fixed-Point Quantity (`OQ-07`):** `quantity_scaled INTEGER NOT NULL CHECK (quantity_scaled > 0 AND quantity_scaled <= 100000000)` (upper bound = `100,000.000` units/kg). Combined with `CHECK (quantity_mode != 'packaged' OR quantity_scaled % 1000 = 0)` so packaged items are guaranteed to be whole selling units at the database level!
- **Dynamic vs. Persisted Totals:** Line subtotals and shopping list estimated totals are **derived dynamically** using exact integer arithmetic (`(quantity_scaled * estimated_unit_price_vnd + 500) // 1000`, half-up rounding to integer VND — see [unit-price-calculation.md](./unit-price-calculation.md) and `ADR-006`). Because `shopping_list_items` snapshots `estimated_unit_price_vnd` and `quantity_scaled` immutably on `COMPLETED` lists, dynamic aggregation guarantees identical historical totals with zero risk of stale denormalized sum drift.
- **Uniqueness (`OQ-08`):** Partial unique index `CREATE UNIQUE INDEX uq_shopping_list_items_list_product ON shopping_list_items (shopping_list_id, product_id) WHERE product_id IS NOT NULL`. Catalog items cannot duplicate within a list (re-adding increments `quantity_scaled`), while manual non-catalog items (`product_id IS NULL`) may have multiple lines.

### 3.7 Synchronization & Conflict Logging (`sync_runs`, `sync_conflicts`)
- Separates `execution_status` (`RUNNING`, `SUCCESS`, `SUCCESS_WITH_WARNINGS`, `FAILED`) from `feed_quality` (`UNASSESSED`, `VALID`, `SUSPICIOUS_COUNT`, `INVALID`) per `OQ-04`.
- `sync_conflicts` stores compact, structured per-field conflict diagnostics (`conflict_field`, `conflicting_values_json`, `resolution_action`, `resolved_value`) instead of retaining 23 MB raw XML payloads.

---

## 4. Reference SQL DDL (Documentation Example Only)

> **Important:** The DDL below is documentation-only for Phase 04 review. No executable Alembic migration or database modification is performed in Phase 04.

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE providers (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    base_url TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE branches (
    id INTEGER PRIMARY KEY,
    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE RESTRICT,
    source_branch_id TEXT NOT NULL,
    source_site_code TEXT NULL,
    name TEXT NOT NULL,
    address TEXT NULL,
    region_code TEXT NULL,
    business_unit_code TEXT NULL,
    open_time TEXT NULL,
    close_time TEXT NULL,
    latitude TEXT NULL,
    longitude TEXT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    last_seen_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (provider_id, source_branch_id)
);

CREATE TABLE categories (
    id INTEGER PRIMARY KEY,
    parent_id INTEGER NULL REFERENCES categories(id) ON DELETE RESTRICT,
    code TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0 CHECK (sort_order >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    is_system_fallback INTEGER NOT NULL DEFAULT 0 CHECK (is_system_fallback IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (parent_id IS NULL OR parent_id != id)
);

CREATE TABLE source_category_mappings (
    id INTEGER PRIMARY KEY,
    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE RESTRICT,
    source_category_key TEXT NOT NULL,
    source_category_name TEXT NULL,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (provider_id, source_category_key)
);

CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE RESTRICT,
    source_product_id TEXT NOT NULL,
    source_name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    brand_raw TEXT NULL,
    brand_normalized TEXT NULL,
    barcode TEXT NULL,
    source_category_raw TEXT NULL,
    source_url TEXT NULL,
    source_image_url TEXT NULL,
    description TEXT NULL,
    auto_category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    manual_category_id INTEGER NULL REFERENCES categories(id) ON DELETE RESTRICT,
    effective_category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    package_type TEXT NOT NULL DEFAULT 'unknown' CHECK (
        package_type IN ('carton','pack','box','pouch','bottle','can','jar','bag','cup','unknown')
    ),
    package_quantity INTEGER NULL CHECK (package_quantity IS NULL OR package_quantity > 0),
    selling_unit TEXT NOT NULL DEFAULT 'unit',
    measurement_dimension TEXT NOT NULL DEFAULT 'unknown' CHECK (
        measurement_dimension IN ('volume','weight','count','unknown')
    ),
    unit_volume_ml REAL NULL CHECK (unit_volume_ml IS NULL OR unit_volume_ml > 0),
    unit_weight_g REAL NULL CHECK (unit_weight_g IS NULL OR unit_weight_g > 0),
    total_volume_ml REAL NULL CHECK (total_volume_ml IS NULL OR total_volume_ml > 0),
    total_weight_g REAL NULL CHECK (total_weight_g IS NULL OR total_weight_g > 0),
    sugar_level TEXT NOT NULL DEFAULT 'unknown' CHECK (
        sugar_level IN ('no_sugar','low_sugar','sweetened','unsweetened_pure','unknown')
    ),
    flavor TEXT NOT NULL DEFAULT 'unknown' CHECK (
        flavor IN ('plain','chocolate','strawberry','vanilla','fruit_other','unknown')
    ),
    milk_processing TEXT NOT NULL DEFAULT 'unknown' CHECK (
        milk_processing IN ('uht','pasteurized','organic','unknown')
    ),
    extra_attributes_json TEXT NULL CHECK (
        extra_attributes_json IS NULL OR json_valid(extra_attributes_json)
    ),
    normalization_confidence TEXT NOT NULL DEFAULT 'unknown' CHECK (
        normalization_confidence IN ('high','ambiguous','unknown')
    ),
    normalization_version TEXT NOT NULL DEFAULT '1.0',
    reference_price_vnd INTEGER NULL CHECK (reference_price_vnd IS NULL OR reference_price_vnd >= 0),
    reference_price_scope TEXT NOT NULL DEFAULT 'provider_default_feed' CHECK (
        reference_price_scope IN ('provider_default_feed','branch_verified','unknown')
    ),
    reference_store_code TEXT NULL,
    reference_availability TEXT NOT NULL DEFAULT 'unknown' CHECK (
        reference_availability IN ('in_stock','out_of_stock','unknown')
    ),
    price_observed_at TEXT NULL,
    price_changed_at TEXT NULL,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    lifecycle_status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (
        lifecycle_status IN ('ACTIVE','INACTIVE')
    ),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (provider_id, source_product_id),
    CHECK (
        effective_category_id IS NOT NULL
        AND auto_category_id IS NOT NULL
        AND effective_category_id = COALESCE(manual_category_id, auto_category_id)
    )
);

CREATE TABLE sync_runs (
    id INTEGER PRIMARY KEY,
    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE RESTRICT,
    trigger_type TEXT NOT NULL DEFAULT 'manual' CHECK (trigger_type IN ('manual')),
    execution_status TEXT NOT NULL CHECK (
        execution_status IN ('RUNNING','SUCCESS','SUCCESS_WITH_WARNINGS','FAILED')
    ),
    feed_quality TEXT NOT NULL DEFAULT 'UNASSESSED' CHECK (
        feed_quality IN ('UNASSESSED','VALID','SUSPICIOUS_COUNT','INVALID')
    ),
    current_stage TEXT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT NULL,
    source_http_status INTEGER NULL,
    source_payload_bytes INTEGER NULL CHECK (source_payload_bytes IS NULL OR source_payload_bytes >= 0),
    baseline_unique_count INTEGER NULL CHECK (baseline_unique_count IS NULL OR baseline_unique_count >= 0),
    raw_record_count INTEGER NOT NULL DEFAULT 0 CHECK (raw_record_count >= 0),
    unique_product_count INTEGER NOT NULL DEFAULT 0 CHECK (unique_product_count >= 0),
    duplicate_record_count INTEGER NOT NULL DEFAULT 0 CHECK (duplicate_record_count >= 0),
    new_product_count INTEGER NOT NULL DEFAULT 0 CHECK (new_product_count >= 0),
    updated_product_count INTEGER NOT NULL DEFAULT 0 CHECK (updated_product_count >= 0),
    price_change_count INTEGER NOT NULL DEFAULT 0 CHECK (price_change_count >= 0),
    conflict_count INTEGER NOT NULL DEFAULT 0 CHECK (conflict_count >= 0),
    missing_product_count INTEGER NOT NULL DEFAULT 0 CHECK (missing_product_count >= 0),
    warning_count INTEGER NOT NULL DEFAULT 0 CHECK (warning_count >= 0),
    error_code TEXT NULL,
    error_summary TEXT NULL,
    retention_deleted_count INTEGER NOT NULL DEFAULT 0 CHECK (retention_deleted_count >= 0),
    retention_status TEXT NOT NULL DEFAULT 'NOT_RUN' CHECK (
        retention_status IN ('NOT_RUN','COMPLETED','FAILED')
    )
);

CREATE TABLE product_price_history (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    sync_run_id INTEGER NOT NULL REFERENCES sync_runs(id) ON DELETE RESTRICT,
    event_type TEXT NOT NULL CHECK (event_type IN ('initial','change')),
    price_vnd INTEGER NOT NULL CHECK (price_vnd >= 0),
    previous_price_vnd INTEGER NULL CHECK (previous_price_vnd IS NULL OR previous_price_vnd >= 0),
    source_store_code TEXT NULL,
    observed_at TEXT NOT NULL,
    CHECK (
        (event_type = 'initial' AND previous_price_vnd IS NULL) OR
        (event_type = 'change' AND previous_price_vnd IS NOT NULL AND price_vnd != previous_price_vnd)
    )
);

CREATE TABLE manual_branch_prices (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    branch_id INTEGER NOT NULL REFERENCES branches(id) ON DELETE RESTRICT,
    price_vnd INTEGER NOT NULL CHECK (price_vnd >= 0),
    note TEXT NULL CHECK (note IS NULL OR length(note) <= 200),
    observed_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (product_id, branch_id)
);

CREATE TABLE shopping_lists (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 120),
    branch_id INTEGER NOT NULL REFERENCES branches(id) ON DELETE RESTRICT,
    status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','SHOPPING','COMPLETED')),
    started_at TEXT NULL,
    completed_at TEXT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (status != 'COMPLETED' OR completed_at IS NOT NULL)
);

CREATE TABLE shopping_list_items (
    id INTEGER PRIMARY KEY,
    shopping_list_id INTEGER NOT NULL REFERENCES shopping_lists(id) ON DELETE CASCADE,
    product_id INTEGER NULL REFERENCES products(id) ON DELETE RESTRICT,
    item_type TEXT NOT NULL CHECK (item_type IN ('catalog','manual')),
    name_snapshot TEXT NOT NULL CHECK (length(trim(name_snapshot)) BETWEEN 1 AND 255),
    selling_unit_snapshot TEXT NULL,
    packaging_snapshot TEXT NULL,
    quantity_mode TEXT NOT NULL DEFAULT 'packaged' CHECK (quantity_mode IN ('packaged','weight')),
    quantity_scaled INTEGER NOT NULL CHECK (quantity_scaled > 0 AND quantity_scaled <= 100000000),
    estimated_unit_price_vnd INTEGER NULL CHECK (
        estimated_unit_price_vnd IS NULL OR estimated_unit_price_vnd >= 0
    ),
    price_source TEXT NOT NULL DEFAULT 'unknown' CHECK (
        price_source IN ('manual_branch','reference','manual_item','unknown')
    ),
    is_price_manually_edited INTEGER NOT NULL DEFAULT 0 CHECK (is_price_manually_edited IN (0, 1)),
    is_collected INTEGER NOT NULL DEFAULT 0 CHECK (is_collected IN (0, 1)),
    sort_order INTEGER NOT NULL DEFAULT 0 CHECK (sort_order >= 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK ((item_type = 'catalog' AND product_id IS NOT NULL) OR (item_type = 'manual' AND product_id IS NULL)),
    CHECK (quantity_mode != 'packaged' OR quantity_scaled % 1000 = 0),
    CHECK ((estimated_unit_price_vnd IS NULL AND price_source = 'unknown') OR (estimated_unit_price_vnd IS NOT NULL AND price_source != 'unknown'))
);

CREATE TABLE sync_conflicts (
    id INTEGER PRIMARY KEY,
    sync_run_id INTEGER NOT NULL REFERENCES sync_runs(id) ON DELETE CASCADE,
    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE RESTRICT,
    source_product_id TEXT NOT NULL,
    product_id INTEGER NULL REFERENCES products(id) ON DELETE SET NULL,
    conflict_field TEXT NOT NULL,
    conflicting_values_json TEXT NOT NULL CHECK (json_valid(conflicting_values_json)),
    resolution_action TEXT NOT NULL CHECK (
        resolution_action IN ('preserved_existing','set_unknown','merged_non_conflicting')
    ),
    resolved_value TEXT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE app_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    default_branch_id INTEGER NULL REFERENCES branches(id) ON DELETE SET NULL,
    show_remote_images INTEGER NOT NULL DEFAULT 0 CHECK (show_remote_images IN (0, 1)),
    default_catalog_sort TEXT NOT NULL DEFAULT 'relevance' CHECK (
        default_catalog_sort IN ('relevance','price_asc','price_desc','unit_price_liter_asc','unit_price_kg_asc','unit_price_unit_asc')
    ),
    updated_at TEXT NOT NULL
);
```
