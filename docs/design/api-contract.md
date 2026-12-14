# REST API Contract – MarketPlan V1.0 (`/api/v1`)

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Base Path:** `/api/v1`  
**Machine-Readable Draft:** [openapi.yaml](./openapi.yaml)  
**Status:** Proposed API Contract (No FastAPI route handlers implemented in Phase 04)

---

## 1. Global API Conventions

### 1.1 General Standards
- **No Global Response Envelope:** Standard FastAPI / REST conventions are used directly (JSON objects for single resources, `{ "items": [...], "pagination": {...} }` for paginated collections). Avoids redundant `{ "success": true, "data": ... }` wrappers.
- **JSON Field Naming:** `snake_case` matching Python/Pydantic v2 conventions.
- **Identifiers:** Positive integers (`int`).
- **Monetary Values (VND):** Exact JSON integers (`>= 0`) or `null` when unknown (never float, never `0` for unknown).
- **Fixed-Point Quantities (`OQ-07`, Proposed in `ADR-006`):**
  - Request & response serialize quantities as **exact decimal strings** (e.g., `"1"`, `"2"`, `"0.5"`, `"1.25"`, `"0.125"`) alongside integer `quantity_scaled` (scale `1000`) in responses for lossless client verification.
  - Up to 3 decimal places accepted for `weight` mode; whole numbers only (`scale == 0` or trailing `.000`) for `packaged` mode. Inputs with >3 decimal places (e.g., `"0.1234"`) or fractional values for packaged items are rejected with HTTP `422` (`INVALID_QUANTITY`), never silently truncated.
- **Timestamps:** ISO-8601 UTC strings with `Z` suffix (`2026-12-11T03:07:23Z`). Frontend converts to `Asia/Ho_Chi_Minh` (`UTC+7`) for display.
- **Nullability:** Unknown prices, measurements, barcodes, and optional metadata are strictly `null`.
- **Pagination:** `page` (default `1`, min `1`), `page_size` (default `24`, min `1`, max `100`). Never returns the entire catalog in one request.

### 1.2 Standard Error Response Schema
All `4xx`/`5xx` domain and validation errors return a consistent JSON structure with appropriate HTTP status codes (never HTTP `200` for errors):

```json
{
  "error": {
    "code": "INVALID_QUANTITY",
    "message": "Packaged products require whole selling-unit quantities.",
    "details": {
      "field": "quantity",
      "received": "1.5",
      "quantity_mode": "packaged"
    }
  }
}
```

### 1.3 Machine-Readable Error Codes

| Error Code | HTTP Status | Trigger Condition |
| --- | ---: | --- |
| `VALIDATION_ERROR` | `422` | Generic Pydantic / query validation failure |
| `PRODUCT_NOT_FOUND` | `404` | Product ID does not exist |
| `PROVIDER_NOT_FOUND` | `404` | Provider ID does not exist |
| `BRANCH_NOT_FOUND` | `404` | Branch ID does not exist |
| `CATEGORY_NOT_FOUND` | `404` | Category ID does not exist |
| `CATEGORY_IN_USE` | `409` | Attempting to deactivate/delete a category still referenced or system fallback `CAT-00` |
| `INVALID_CATEGORY_HIERARCHY` | `422` | Self-parenting or circular ancestor cycle detected (`OQ-01`) |
| `INVALID_QUANTITY` | `422` | Non-positive quantity, >3 decimals, or fractional quantity on packaged product (`OQ-07`) |
| `INVALID_PRICE` | `422` | Negative or non-integer VND price |
| `MANUAL_PRICE_NOT_FOUND` | `404` | No manual branch price exists for `(product_id, branch_id)` |
| `SHOPPING_LIST_NOT_FOUND` | `404` | Shopping list ID does not exist |
| `SHOPPING_LIST_ITEM_NOT_FOUND` | `404` | Item ID does not exist on that shopping list |
| `SHOPPING_LIST_COMPLETED` | `409` | Mutating a `COMPLETED` shopping list or its items (`BR-SHOP-09`) |
| `INVALID_STATE_TRANSITION` | `409` | Disallowed shopping list status transition |
| `UNCHECKED_ITEMS_CONFIRMATION_REQUIRED` | `409` | Completing a list with unchecked items when `confirm_unchecked` is `false` (`OQ-09`) |
| `PRICE_REFRESH_CONFLICT` | `409` | Preview token/hash no longer matches current resolved prices or item states (`OQ-10`) |
| `SYNC_RUN_NOT_FOUND` | `404` | Sync run ID does not exist |
| `SYNC_ALREADY_RUNNING` | `409` | Manual sync triggered while another run for that provider is `RUNNING` (`BR-SYNC-03`) |
| `SOURCE_USAGE_NOT_AUTHORIZED` | `403` | Live GO! sync triggered while `GO_LIVE_SYNC_AUTHORIZED=false` (`OQ-13`) |
| `SOURCE_DATA_INVALID` | `502` | External provider returned malformed XML/JSON or invalid payload |

---

## 2. Endpoint Inventory Summary (38 Endpoints)

| Module | Endpoints | Count |
| --- | --- | ---: |
| **System (Existing)** | `GET /health` | 1 |
| **Dashboard** | `GET /dashboard` | 1 |
| **Providers & Branches** | `GET /providers`, `GET /providers/{provider_id}/branches`, `GET /branches/{branch_id}` | 3 |
| **Categories** | `GET /categories`, `GET /categories/{category_id}`, `POST /categories`, `PATCH /categories/{category_id}`, `PUT /products/{product_id}/category`, `DELETE /products/{product_id}/category` | 6 |
| **Product Catalog** | `GET /products`, `GET /products/facets`, `GET /products/{product_id}` | 3 |
| **Price Management** | `GET /products/{product_id}/price-history`, `GET /products/{product_id}/manual-prices`, `PUT /products/{product_id}/manual-prices/{branch_id}`, `DELETE /products/{product_id}/manual-prices/{branch_id}` | 4 |
| **Shopping Planner** | `GET /shopping-lists`, `POST /shopping-lists`, `GET /shopping-lists/{list_id}`, `PATCH /shopping-lists/{list_id}`, `DELETE /shopping-lists/{list_id}`, `POST /shopping-lists/{list_id}/items`, `PATCH /shopping-lists/{list_id}/items/{item_id}`, `DELETE /shopping-lists/{list_id}/items/{item_id}`, `POST /shopping-lists/{list_id}/start`, `POST /shopping-lists/{list_id}/complete`, `POST /shopping-lists/{list_id}/duplicate`, `POST /shopping-lists/{list_id}/price-refresh/preview`, `POST /shopping-lists/{list_id}/price-refresh/apply` | 13 |
| **Synchronization & Maintenance** | `POST /sync/runs`, `GET /sync/runs`, `GET /sync/runs/{run_id}`, `GET /sync/runs/{run_id}/conflicts`, `POST /maintenance/price-history-cleanup` | 5 |
| **Settings** | `GET /settings`, `PATCH /settings` | 2 |
| **Total** | *(1 existing `/health` + 37 newly designed endpoints)* | **38** |

---

## 3. Detailed Endpoint Specifications by Module

### 3.1 Dashboard Module

#### `GET /api/v1/dashboard`
- **Purpose:** Aggregate overview for `SCR-01` (active product count, missing-from-feed count, latest sync status/timestamp, active `DRAFT`/`SHOPPING` lists with estimated totals, quick category shortcuts, default branch).
- **Requirements:** `FR-01-01`–`FR-01-07`, `FR-02-03`, `BD-06`.
- **Query Params:** `branch_id` (optional int; defaults to `app_settings.default_branch_id`).
- **Status Codes:** `200 OK`, `404 BRANCH_NOT_FOUND`.
- **Transaction / Idempotency:** Read-only, idempotent.
- **Example Response (`200 OK`):**
```json
{
  "selected_branch": { "id": 1, "name": "GO! NHA TRANG", "source_site_code": "130" },
  "catalog_summary": { "active_product_count": 11992, "missing_from_feed_count": 0 },
  "latest_sync": {
    "id": 1,
    "execution_status": "SUCCESS",
    "feed_quality": "VALID",
    "completed_at": "2026-12-11T03:07:23Z",
    "is_running": false
  },
  "active_shopping_lists": [
    {
      "id": 1,
      "name": "Đi siêu thị cuối tuần – 14/12",
      "status": "DRAFT",
      "branch_name": "GO! NHA TRANG",
      "total_item_count": 2,
      "collected_item_count": 0,
      "known_estimated_subtotal_vnd": 487500,
      "unknown_price_item_count": 0,
      "is_estimated_total_complete": true
    }
  ],
  "quick_categories": [
    { "id": 31, "code": "CAT-03-01", "slug": "sua-tuoi", "name": "Sữa tươi", "product_count": 142 }
  ]
}
```

---

### 3.2 Provider and Branch Module

#### `GET /api/v1/providers`
- **Purpose:** List registered supermarket providers (`GO! Vietnam` in V1.0).
- **Requirements:** `FR-02-01`, `FR-02-04`, `FR-02-06`, `BD-07`.
- **Status Codes:** `200 OK`. Read-only, idempotent.

#### `GET /api/v1/providers/{provider_id}/branches`
- **Purpose:** List branches for a provider (45 GO! branches) with optional search `q` and `is_active` filter.
- **Requirements:** `FR-02-02`, `FR-02-03`.
- **Status Codes:** `200 OK`, `404 PROVIDER_NOT_FOUND`. Read-only, idempotent.

#### `GET /api/v1/branches/{branch_id}`
- **Purpose:** Retrieve single branch metadata (`storeID`, `site_code`, address, hours, coordinates).
- **Requirements:** `FR-02-02`, `FR-02-03`.
- **Status Codes:** `200 OK`, `404 BRANCH_NOT_FOUND`. Read-only, idempotent.

---

### 3.3 Category Module

#### `GET /api/v1/categories`
- **Purpose:** Retrieve internal category hierarchy (nested tree or flat list via `view=tree|flat`) with active product counts per node and optional `include_inactive=false`.
- **Requirements:** `FR-04-01`, `FR-04-05`, `OQ-01`.
- **Status Codes:** `200 OK`. Read-only, idempotent.

#### `GET /api/v1/categories/{category_id}`
- **Purpose:** Retrieve single category details, parent/children summary, and mapped source category keys.
- **Requirements:** `FR-04-01`, `FR-04-02`, `FR-04-07`.
- **Status Codes:** `200 OK`, `404 CATEGORY_NOT_FOUND`. Read-only, idempotent.

#### `POST /api/v1/categories`
- **Purpose:** Create a custom internal category under an optional `parent_id`.
- **Requirements:** `FR-04-06`, `OQ-01`.
- **Validation:** `name` 1–160 chars, unique `code` and `slug`, valid `parent_id` if provided.
- **Status Codes:** `201 Created`, `404 CATEGORY_NOT_FOUND` (parent), `409` (duplicate code/slug), `422 VALIDATION_ERROR`.
- **Transaction:** Single write transaction. Non-idempotent (creates new resource).

#### `PATCH /api/v1/categories/{category_id}`
- **Purpose:** Rename, reorder, reparent, or activate/deactivate a category.
- **Requirements:** `FR-04-06`, `OQ-01`, `BR-CAT-06`.
- **Validation:** Rejects self-parenting or ancestor cycles (`INVALID_CATEGORY_HIERARCHY`, `422`); rejects deactivating `CAT-00` or categories with active assigned products (`CATEGORY_IN_USE`, `409`).
- **Transaction:** Single write transaction; if `name` changes, re-indexes affected `products_fts` rows in the same transaction.

#### `PUT /api/v1/products/{product_id}/category`
- **Purpose:** Manually assign/override a product's internal category (`manual_category_id` + `effective_category_id`), preserving `auto_category_id` and `source_category_raw`.
- **Requirements:** `FR-04-04`, `OQ-02`, `BR-CAT-03`, `AC-H`.
- **Request:** `{ "category_id": 31 }`
- **Status Codes:** `200 OK`, `404 PRODUCT_NOT_FOUND`, `404 CATEGORY_NOT_FOUND`.
- **Transaction / Idempotency:** Single write transaction updating `products` + `products_fts`. Idempotent.

#### `DELETE /api/v1/products/{product_id}/category`
- **Purpose:** **Reset to Auto** — clears `manual_category_id = NULL` and restores `effective_category_id = auto_category_id`.
- **Requirements:** `FR-04-04`, `OQ-02`, `BR-CAT-03`.
- **Status Codes:** `200 OK` (returns updated classification object), `404 PRODUCT_NOT_FOUND`.
- **Transaction / Idempotency:** Single write transaction updating `products` + `products_fts`. Idempotent.

---

### 3.4 Product Catalog Module

#### `GET /api/v1/products`
- **Purpose:** Search, filter, sort, and paginate catalog products with branch-aware effective price resolution and normalized unit prices.
- **Requirements:** `FR-03-01`, `FR-03-04`–`09`, `FR-05-01`–`14`, `AC-A`, `AC-I`, `NFR-03`.
- **Query Parameters:**
  - `q` (string, optional): Vietnamese accented/unaccented FTS5 query or exact barcode (`8–14` digits).
  - `category_id` (int, optional): Filters by category **and all descendants** via recursive CTE.
  - `brand` (repeated string, optional): Multi-select `OR` within brands.
  - `package_type` (repeated enum, optional): Multi-select `OR` (`carton`, `pack`, `box`, `pouch`, `bottle`, `can`, `jar`, `bag`, `cup`). Never matches `'unknown'` (`BR-SEARCH-01`).
  - `package_quantity` (int, optional): Exact package quantity (e.g., `48`, `4`).
  - `min_volume_ml`, `max_volume_ml` (number, optional): Unit volume filter (`ml`).
  - `min_weight_g`, `max_weight_g` (number, optional): Unit weight filter (`g`).
  - `sugar_level` (repeated enum, optional): Dairy facet (`no_sugar`, `low_sugar`, `sweetened`, `unsweetened_pure`).
  - `flavor` (repeated enum, optional): Dairy facet.
  - `min_price`, `max_price` (int VND, optional): Filter on **effective resolved price** for `branch_id`; validates `min_price <= max_price`.
  - `availability` (enum, optional): `in_stock`, `out_of_stock`, `all` (default `all`).
  - `include_missing` (bool, default `false`): Include `missing_from_feed` products (`OQ-04`).
  - `branch_id` (int, optional): Branch context for resolving `manual_branch_prices` (defaults to `app_settings.default_branch_id`).
  - `sort` (enum, default `relevance` when `q` present else `name_asc`): `relevance`, `name_asc`, `price_asc`, `price_desc`, `unit_price_liter_asc`, `unit_price_liter_desc`, `unit_price_kg_asc`, `unit_price_kg_desc`, `unit_price_unit_asc`. Unknown prices and non-comparable/ambiguous unit prices always sort **last** (`NULLS LAST`), with deterministic tie-breaker `products.id ASC`.
  - `page` (int, default `1`), `page_size` (int, default `24`, max `100`).
- **Filter Semantics:** Logical `AND` across different filter groups; logical `OR` within repeated multi-select parameters.
- **Status Codes:** `200 OK`, `404 BRANCH_NOT_FOUND`, `422 VALIDATION_ERROR`. Read-only, idempotent.

#### `GET /api/v1/products/facets`
- **Purpose:** Separate lightweight facet-aggregation endpoint returning available brands, package types, sugar levels, and price min/max for the current query/category context. Separated from `GET /api/v1/products` so page turns (`page=2, 3`) do not recompute facet counts.
- **Requirements:** `FR-05-05`–`FR-05-10`, `FR-05-14`.
- **Status Codes:** `200 OK`, `422 VALIDATION_ERROR`. Read-only, idempotent.

#### `GET /api/v1/products/{product_id}`
- **Purpose:** Retrieve full product details for `SCR-03`, including normalized specs, classification provenance (`auto_category`, `manual_category`, `effective_category`, `source_category_raw`), active effective price, reference price with `price_observed_at` / `price_changed_at` / `is_reference_price_stale` (>7 days per `OQ-12`), manual branch override with `is_manual_price_stale` (>30 days per `OQ-05`), and normalized unit prices.
- **Requirements:** `FR-03-02`–`FR-03-10`, `FR-04-07`, `FR-06-01`, `FR-06-02`, `FR-06-07`–`10`, `OQ-05`, `OQ-12`.
- **Query Params:** `branch_id` (optional int).
- **Status Codes:** `200 OK`, `404 PRODUCT_NOT_FOUND`, `404 BRANCH_NOT_FOUND`. Read-only, idempotent.

---

### 3.5 Price Management Module

#### `GET /api/v1/products/{product_id}/price-history`
- **Purpose:** Retrieve chronological observed reference price events within the logical **12-month retention window** (`OQ-06`), including `retention_months: 12`, `cutoff_at`, `current_reference_price_vnd`, and event list (`event_type`, `price_vnd`, `previous_price_vnd`, `delta_vnd`, `observed_at`, `sync_run_id`).
- **Requirements:** `FR-06-05`, `FR-06-06`, `BD-05`, `OQ-06`.
- **Status Codes:** `200 OK`, `404 PRODUCT_NOT_FOUND`. Read-only, idempotent.

#### `GET /api/v1/products/{product_id}/manual-prices`
- **Purpose:** List all manual branch price overrides for a product across branches, each with `observed_at` and `is_stale` (`> 30 days`, `OQ-05`).
- **Requirements:** `FR-06-03`, `FR-06-10`, `OQ-05`.
- **Status Codes:** `200 OK`, `404 PRODUCT_NOT_FOUND`. Read-only, idempotent.

#### `PUT /api/v1/products/{product_id}/manual-prices/{branch_id}`
- **Purpose:** Create or update a manual branch-specific price override (`price_vnd >= 0`, optional `note <= 200` chars, optional `observed_at` defaulting to `now_utc`). Never modifies `products.reference_price_vnd` (`BR-PRICE-02`).
- **Requirements:** `FR-06-03`, `BD-01`, `OQ-05`, `AC-B`.
- **Status Codes:** `200 OK`, `404 PRODUCT_NOT_FOUND`, `404 BRANCH_NOT_FOUND`, `422 INVALID_PRICE`.
- **Transaction / Idempotency:** Single upsert transaction. Idempotent.

#### `DELETE /api/v1/products/{product_id}/manual-prices/{branch_id}`
- **Purpose:** Remove a manual branch price override so resolution reverts to the latest reference price (or unknown).
- **Requirements:** `FR-06-04`, `BD-01`.
- **Status Codes:** `204 No Content`, `404 PRODUCT_NOT_FOUND`, `404 BRANCH_NOT_FOUND`, `404 MANUAL_PRICE_NOT_FOUND`.
- **Transaction / Idempotency:** Single delete transaction.

---

### 3.6 Shopping List Module

#### `GET /api/v1/shopping-lists`
- **Purpose:** List shopping lists filtered by `status` (`DRAFT`, `SHOPPING`, `COMPLETED`, or `active` = `DRAFT`+`SHOPPING`), paginated, with summary totals (`known_estimated_subtotal_vnd`, `unknown_price_item_count`, `is_estimated_total_complete`, `total_item_count`, `collected_item_count`).
- **Requirements:** `FR-07-01`, `FR-07-08`, `FR-07-11`, `BD-06`.
- **Status Codes:** `200 OK`. Read-only, idempotent.

#### `POST /api/v1/shopping-lists`
- **Purpose:** Create a new `DRAFT` shopping list bound to one intended `branch_id`.
- **Requirements:** `FR-07-01`, `FR-07-02`, `FR-07-03`, `BR-SHOP-01`.
- **Request:** `{ "name": "Đi siêu thị cuối tuần – 14/12", "branch_id": 1 }`
- **Status Codes:** `201 Created`, `404 BRANCH_NOT_FOUND`, `422 VALIDATION_ERROR`.

#### `GET /api/v1/shopping-lists/{list_id}`
- **Purpose:** Retrieve full shopping list with all items, fixed-point quantities (`quantity` decimal string + `quantity_scaled` int), computed integer VND line subtotals, and summary totals (`known_estimated_subtotal_vnd`, `unknown_price_item_count`, `is_estimated_total_complete`, `total_item_count`, `collected_item_count`).
- **Requirements:** `FR-07-08`, `FR-07-11`, `BR-SHOP-04`, `BR-SHOP-08`, `BR-SHOP-11`, `AC-F`, `AC-G`.
- **Status Codes:** `200 OK`, `404 SHOPPING_LIST_NOT_FOUND`. Read-only, idempotent.

#### `PATCH /api/v1/shopping-lists/{list_id}`
- **Purpose:** Rename a `DRAFT`/`SHOPPING` list, or change its intended `branch_id` (**`DRAFT` status only per `TQ-09`**; changing `branch_id` rejects `SHOPPING`/`COMPLETED` lists with `409 INVALID_STATE_TRANSITION`, validates provider compatibility, preserves manual item overrides, and never silently overwrites existing item price snapshots per `BR-SHOP-01`).
- **Requirements:** `FR-07-02`, `FR-07-03`, `BR-SHOP-01`, `BR-SHOP-09`.
- **Status Codes:** `200 OK`, `404 SHOPPING_LIST_NOT_FOUND`, `404 BRANCH_NOT_FOUND`, `409 SHOPPING_LIST_COMPLETED`, `422 VALIDATION_ERROR`.

#### `DELETE /api/v1/shopping-lists/{list_id}`
- **Purpose:** Delete a `DRAFT` or `SHOPPING` shopping list (cascading to its items). Rejects deleting `COMPLETED` lists (`409 SHOPPING_LIST_COMPLETED`) to preserve historical data (`OQ-09`, `BR-SHOP-09`).
- **Requirements:** `FR-07-10`, `BR-SHOP-09`.
- **Status Codes:** `204 No Content`, `404 SHOPPING_LIST_NOT_FOUND`, `409 SHOPPING_LIST_COMPLETED`.

#### `POST /api/v1/shopping-lists/{list_id}/items`
- **Purpose:** Add a catalog product (`item_type="catalog"`, `product_id`, `quantity`) or manual non-catalog item (`item_type="manual"`, `name`, `quantity`, `quantity_mode`, `selling_unit`, optional `estimated_unit_price_vnd`).
- **Duplicate Catalog Behavior (`OQ-08`, `TQ-08`, `BR-SHOP-13`):** If `product_id` already exists on `list_id`, atomically increments `quantity_scaled` (`BEGIN IMMEDIATE`), **resets `is_collected = false`** (`TQ-08`), preserves any existing manually edited price (`is_price_manually_edited = 1`), and returns `200 OK` with `merged_existing: true` (new items return `201 Created` with `merged_existing: false`). Manual items (`product_id IS NULL`) always create a new line.
- **Requirements:** `FR-03-11`, `FR-07-04`, `FR-07-13`, `OQ-07`, `OQ-08`, `AC-C`, `AC-G`.
- **Status Codes:** `201 Created`, `200 OK` (merged existing catalog item), `404 SHOPPING_LIST_NOT_FOUND`, `404 PRODUCT_NOT_FOUND`, `409 SHOPPING_LIST_COMPLETED`, `422 INVALID_QUANTITY`, `422 INVALID_PRICE`.

#### `PATCH /api/v1/shopping-lists/{list_id}/items/{item_id}`
- **Purpose:** Update `quantity`, `estimated_unit_price_vnd` (sets `is_price_manually_edited = true`), `is_collected` (auto-transitions `DRAFT -> SHOPPING` on first check if desired), or `name`/`selling_unit` (manual items).
- **Requirements:** `FR-07-05`, `FR-07-07`, `FR-07-09`, `OQ-07`, `AC-F`.
- **Status Codes:** `200 OK`, `404`, `409 SHOPPING_LIST_COMPLETED`, `422 INVALID_QUANTITY`, `422 INVALID_PRICE`.

#### `DELETE /api/v1/shopping-lists/{list_id}/items/{item_id}`
- **Purpose:** Remove an item from a `DRAFT`/`SHOPPING` list.
- **Requirements:** `FR-07-06`, `BR-SHOP-09`.
- **Status Codes:** `204 No Content`, `404`, `409 SHOPPING_LIST_COMPLETED`.

#### `POST /api/v1/shopping-lists/{list_id}/start`
- **Purpose:** Explicitly transition `DRAFT -> SHOPPING` (sets `started_at`).
- **Requirements:** `FR-07-09`, `UC-15`.
- **Status Codes:** `200 OK`, `404`, `409 INVALID_STATE_TRANSITION` / `SHOPPING_LIST_COMPLETED`.

#### `POST /api/v1/shopping-lists/{list_id}/complete`
- **Purpose:** Transition `DRAFT`/`SHOPPING -> COMPLETED`, freezing the list (`BR-SHOP-09`).
- **Request:** `{ "confirm_unchecked": false }` (optional; default `false`).
- **Unchecked Guard (`OQ-09`, `BR-SHOP-14`):** If any item has `is_collected = false` and `confirm_unchecked` is not `true`, returns `409 Conflict` with code `UNCHECKED_ITEMS_CONFIRMATION_REQUIRED` and `details: { "unchecked_count": N, "collected_count": M }`.
- **Requirements:** `FR-07-10`, `OQ-09`, `BR-SHOP-09`, `BR-SHOP-14`.
- **Status Codes:** `200 OK`, `404`, `409 UNCHECKED_ITEMS_CONFIRMATION_REQUIRED`, `409 SHOPPING_LIST_COMPLETED`.

#### `POST /api/v1/shopping-lists/{list_id}/duplicate`
- **Purpose:** Duplicate any list (`DRAFT`, `SHOPPING`, or `COMPLETED`) into a new `DRAFT` list with all `is_collected = false` and fresh resolved prices for catalog items.
- **Requirements:** `FR-07-12`, `UC-17`.
- **Status Codes:** `201 Created`, `404 SHOPPING_LIST_NOT_FOUND`.

#### `POST /api/v1/shopping-lists/{list_id}/price-refresh/preview`
- **Purpose:** Compute a read-only diff of current resolved prices vs. item snapshots for all catalog items on the list (`OQ-10`).
- **Response Fields:** `preview_token` (SHA-256 fingerprint of `(item_id, current_snapshot_price, proposed_price, proposed_source)` for stale-preview conflict protection), plus `changes[]` containing `item_id`, `product_id`, `name_snapshot`, `existing_price_vnd`, `proposed_price_vnd`, `price_delta_vnd`, `existing_price_source`, `proposed_price_source`, `is_price_manually_edited`, `skipped_by_default` (`true` when manually edited).
- **Requirements:** `FR-07-14`, `OQ-10`, `BR-SHOP-07`, `AC-C`.
- **Status Codes:** `200 OK`, `404`, `409 SHOPPING_LIST_COMPLETED`. Read-only, idempotent.

#### `POST /api/v1/shopping-lists/{list_id}/price-refresh/apply`
- **Purpose:** Apply confirmed price refresh changes from a preview.
- **Request:** `{ "preview_token": "<sha256>", "include_item_ids": [1, 3] }` (defaults to applying only non-manually-edited changed items unless explicitly included in `include_item_ids`).
- **Stale Preview Prevention (`ADR-010`):** Inside a single `BEGIN IMMEDIATE` transaction, recomputes the fingerprint from live DB state. If any target item's current snapshot or resolved catalog/branch price changed since the preview was generated, rejects with HTTP `409 Conflict` (`PRICE_REFRESH_CONFLICT`) so no silent overwrite occurs.
- **Requirements:** `FR-07-14`, `OQ-10`, `BR-SHOP-07`.
- **Status Codes:** `200 OK`, `404`, `409 SHOPPING_LIST_COMPLETED`, `409 PRICE_REFRESH_CONFLICT`.

---

### 3.7 Synchronization & Maintenance Module

#### `POST /api/v1/sync/runs`
- **Purpose:** Manually trigger a synchronization run for a provider (`go_market`).
- **Execution Model (Proposed in `ADR-009`):** Launches the sync inside FastAPI's in-process `BackgroundTasks` (or dedicated single background worker thread) after synchronously verifying the `OQ-13` authorization guard and acquiring the DB single-flight lock (`Tx 1`), returning **`202 Accepted`** immediately with the `RUNNING` `sync_run` object so `SCR-07` can poll `GET /api/v1/sync/runs/{run_id}` for live stage progress (`FR-08-09`) without hitting Nginx/HTTP proxy timeouts during ~10–15s XML downloads.
- **Request:** `{ "provider_code": "go_market" }`
- **Guards:**
  - If `SYNC_PROVIDER_MODE == "live"` and `GO_LIVE_SYNC_AUTHORIZED == False` -> **`403 Forbidden`** (`SOURCE_USAGE_NOT_AUTHORIZED`, `OQ-13`).
  - If a `RUNNING` run already exists for that provider -> **`409 Conflict`** (`SYNC_ALREADY_RUNNING`, `BR-SYNC-03`).
- **Requirements:** `FR-08-01`–`FR-08-10`, `BD-04`, `OQ-13`, `BR-SYNC-01`–`03`.
- **Status Codes:** `202 Accepted`, `403 SOURCE_USAGE_NOT_AUTHORIZED`, `404 PROVIDER_NOT_FOUND`, `409 SYNC_ALREADY_RUNNING`.

#### `GET /api/v1/sync/runs`
- **Purpose:** Paginated reverse-chronological synchronization run history (`SCR-07`).
- **Requirements:** `FR-08-11`, `BR-SYNC-10`.
- **Status Codes:** `200 OK`. Read-only, idempotent.

#### `GET /api/v1/sync/runs/{run_id}`
- **Purpose:** Retrieve full details and live `current_stage` / counters / `feed_quality` / `retention_status` of a specific sync run.
- **Requirements:** `FR-08-09`, `FR-08-10`, `OQ-04`.
- **Status Codes:** `200 OK`, `404 SYNC_RUN_NOT_FOUND`. Read-only, idempotent.

#### `GET /api/v1/sync/runs/{run_id}/conflicts`
- **Purpose:** Paginated list of `sync_conflicts` recorded during a sync run (`OQ-03`).
- **Requirements:** `FR-08-06`, `FR-08-10`, `OQ-03`, `BR-SYNC-13`.
- **Status Codes:** `200 OK`, `404 SYNC_RUN_NOT_FOUND`. Read-only, idempotent.

#### `POST /api/v1/maintenance/price-history-cleanup`
- **Purpose:** Optional explicit user-triggered maintenance operation to prune `product_price_history` rows older than 12 calendar months without running a full catalog sync (`OQ-06`, `ADR-007`). Never deletes current reference prices, manual prices, or shopping list snapshots.
- **Requirements:** `OQ-06`, `BR-PRICE-11`.
- **Status Codes:** `200 OK` (`{ "cutoff_at": "...", "deleted_count": 42 }`). Idempotent for the same cutoff window.

---

### 3.8 Settings Module

#### `GET /api/v1/settings` & `PATCH /api/v1/settings`
- **Purpose:** Read and update the single-row `app_settings` (`default_branch_id`, `show_remote_images` defaulting to `false` per `OQ-13`, `default_catalog_sort`).
- **Justification:** Required by `FR-02-03` and `SCR-08` so the user's preferred shopping branch (e.g., GO! Nha Trang) and remote-image toggle persist consistently across desktop and mobile devices. No budget, auto-sync, or unsupported-provider settings exist.
- **Status Codes:** `200 OK`, `404 BRANCH_NOT_FOUND`, `422 VALIDATION_ERROR`.
