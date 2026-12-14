# Physical Data Dictionary – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Companion Documents:** [database-design.md](./database-design.md), [entity-relationship-diagram.md](./entity-relationship-diagram.md), [index-strategy.md](./index-strategy.md)

This document specifies every table, column, SQLite storage class, intended SQLAlchemy 2 type, nullability, default, key, constraint, delete behavior, related requirements, and verified example record for the 12 relational tables and 1 FTS5 virtual table.

---

## 1. `providers`

- **Business Purpose:** Registry of supported supermarket data providers (GO! Vietnam in V1.0; preserves multi-provider extensibility per `BD-07`).
- **Delete Behavior:** `ON DELETE RESTRICT` from all child tables (`branches`, `products`, `source_category_mappings`, `sync_runs`, `sync_conflicts`). Providers are deactivated via `is_active = 0`, never hard-deleted.
- **Related Requirements:** `BD-07`, `FR-02-01`, `FR-02-04`, `FR-02-06`, `NFR-10`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `code` | `TEXT` | `String(50)` | No | — | `UNIQUE` (e.g., `'go_market'`) |
| `name` | `TEXT` | `String(120)` | No | — | — |
| `base_url` | `TEXT` | `String(255)` | No | — | — |
| `is_active` | `INTEGER` | `Boolean` | No | `1` | `CHECK (is_active IN (0, 1))` |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Record:** `(1, 'go_market', 'GO! Vietnam', 'https://sieuthi-go.vn', 1, '2026-12-11T03:00:00Z', '2026-12-11T03:00:00Z')`

---

## 2. `branches`

- **Business Purpose:** Stores physical supermarket branches synced from a provider (e.g., 45 GO! Vietnam branches including GO! Nha Trang `storeID=18`, `site_code=130`).
- **Delete Behavior:** `provider_id ON DELETE RESTRICT`. Referenced by `manual_branch_prices` (`RESTRICT`), `shopping_lists` (`RESTRICT`), and `app_settings` (`SET NULL`).
- **Related Requirements:** `BD-01`, `FR-02-02`, `FR-02-03`, `FR-08-02`, `BR-SHOP-01`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `provider_id` | `INTEGER` | `Integer` | No | — | `FK -> providers(id) ON DELETE RESTRICT`, `UQ(provider_id, source_branch_id)` |
| `source_branch_id` | `TEXT` | `String(64)` | No | — | Provider branch ID (e.g., `'18'`), `UQ(provider_id, source_branch_id)` |
| `source_site_code` | `TEXT` | `String(64)` | Yes | `NULL` | Secondary store code (e.g., `'130'` for GO! Nha Trang) |
| `name` | `TEXT` | `String(160)` | No | — | e.g., `'GO! NHA TRANG'` |
| `address` | `TEXT` | `Text` | Yes | `NULL` | Full branch address |
| `region_code` | `TEXT` | `String(32)` | Yes | `NULL` | e.g., `'2'` (Central Vietnam) |
| `business_unit_code` | `TEXT` | `String(32)` | Yes | `NULL` | e.g., `'1'` (GO!/Big C), `'2'` (mini go!) |
| `open_time` | `TEXT` | `String(16)` | Yes | `NULL` | e.g., `'08:00'` |
| `close_time` | `TEXT` | `String(16)` | Yes | `NULL` | e.g., `'22:00'` |
| `latitude` | `TEXT` | `String(32)` | Yes | `NULL` | Decimal coordinate string (e.g., `'12.25625'`) |
| `longitude` | `TEXT` | `String(32)` | Yes | `NULL` | Decimal coordinate string (e.g., `'109.17026'`) |
| `is_active` | `INTEGER` | `Boolean` | No | `1` | `CHECK (is_active IN (0, 1))` |
| `last_seen_at` | `TEXT` | `DateTime(timezone=True)` | No | — | Last sync observing this branch |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Record:** `(1, 1, '18', '130', 'GO! NHA TRANG', 'Trung tâm thương mại GO! Nha Trang, lô số 4, đường 19/5...', '2', '1', '08:00', '22:00', '12.25625', '109.17026', 1, '2026-12-11T03:07:23Z', '2026-12-11T03:07:23Z', '2026-12-11T03:07:23Z')`

---

## 3. `categories`

- **Business Purpose:** Independent internal Vietnamese grocery taxonomy (`BD-03`, `OQ-01`) supporting 2 initial levels and arbitrary deeper nesting via self-referencing `parent_id`, plus protected `CAT-00` fallback.
- **Delete Behavior:** `parent_id ON DELETE RESTRICT`; referenced by `products` and `source_category_mappings` with `ON DELETE RESTRICT`.
- **Related Requirements:** `BD-03`, `OQ-01`, `FR-04-01`, `FR-04-05`, `FR-04-06`, `BR-CAT-01`, `BR-CAT-04`, `BR-CAT-06`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `parent_id` | `INTEGER` | `Integer` | Yes | `NULL` | `FK -> categories(id) ON DELETE RESTRICT`, `CHECK (parent_id IS NULL OR parent_id != id)` |
| `code` | `TEXT` | `String(64)` | No | — | `UNIQUE` (e.g., `'CAT-03'`, `'CAT-03-01'`, `'CAT-00'`) |
| `slug` | `TEXT` | `String(120)` | No | — | `UNIQUE` (e.g., `'sua-tuoi'`) |
| `name` | `TEXT` | `String(160)` | No | — | Vietnamese display name (e.g., `'Sữa tươi'`) |
| `sort_order` | `INTEGER` | `Integer` | No | `0` | `CHECK (sort_order >= 0)` |
| `is_active` | `INTEGER` | `Boolean` | No | `1` | `CHECK (is_active IN (0, 1))` |
| `is_system_fallback` | `INTEGER` | `Boolean` | No | `0` | `CHECK (is_system_fallback IN (0, 1))`; partial unique `WHERE is_system_fallback = 1` |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Records:**
  - Root: `(3, NULL, 'CAT-03', 'sua-che-pham-sua', 'Sữa & Chế phẩm sữa', 30, 1, 0, ...)`
  - Child: `(31, 3, 'CAT-03-01', 'sua-tuoi', 'Sữa tươi', 10, 1, 0, ...)`
  - Fallback: `(1, NULL, 'CAT-00', 'chua-phan-loai', 'Chưa phân loại', 999, 1, 1, ...)`

---

## 4. `source_category_mappings`

- **Business Purpose:** Maps provider source category keys (e.g., GO! `google_product_category` ID `'4258'` or slug `'sua-cac-loai'`) to default internal categories used when fine-grained subtype rules do not override.
- **Delete Behavior:** `provider_id` and `category_id` both `ON DELETE RESTRICT`.
- **Related Requirements:** `BD-03`, `FR-04-02`, `FR-04-07`, `BR-CAT-02`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `provider_id` | `INTEGER` | `Integer` | No | — | `FK -> providers(id) ON DELETE RESTRICT`, `UQ(provider_id, source_category_key)` |
| `source_category_key` | `TEXT` | `String(120)` | No | — | e.g., `'4258'`, `'432'`, `'423'` |
| `source_category_name` | `TEXT` | `String(160)` | Yes | `NULL` | e.g., `'Sữa Các Loại (sua-cac-loai)'` |
| `category_id` | `INTEGER` | `Integer` | No | — | `FK -> categories(id) ON DELETE RESTRICT` |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Record:** `(1, 1, '4258', 'Sữa Các Loại', 3, '2026-12-11T03:00:00Z', '2026-12-11T03:00:00Z')`

---

## 5. `products`

- **Business Purpose:** Core provider-scoped product catalog holding raw source fields, normalized packaging/measurements/dairy attributes, independent auto/manual classification, latest reference price, and lifecycle tracking.
- **Delete Behavior:** `provider_id` and category FKs `ON DELETE RESTRICT`. Products are **never** hard-deleted (`BR-SYNC-06`, `OQ-04`) to preserve price history, manual overrides, and shopping list references.
- **Related Requirements:** `BD-01`, `BD-03`, `BD-05`, `OQ-02`, `OQ-03`, `OQ-04`, `OQ-12`, `FR-03-01`–`FR-03-10`, `FR-04-04`, `FR-04-07`, `FR-05-04`–`FR-05-14`, `FR-06-01`, `FR-06-02`, `FR-08-03`–`FR-08-07`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` (also `products_fts.rowid`) |
| `provider_id` | `INTEGER` | `Integer` | No | — | `FK -> providers(id) ON DELETE RESTRICT`, `UQ(provider_id, source_product_id)` |
| `source_product_id` | `TEXT` | `String(64)` | No | — | GO! `g:id` (e.g., `'892001'`), `UQ(provider_id, source_product_id)` |
| `source_name` | `TEXT` | `String(500)` | No | — | Raw `g:title` |
| `normalized_name` | `TEXT` | `String(500)` | No | — | Whitespace/typo-cleaned display title |
| `brand_raw` | `TEXT` | `String(160)` | Yes | `NULL` | Raw `g:brand` (e.g., `'Dalat Milk (Việt Nam)'`) |
| `brand_normalized` | `TEXT` | `String(120)` | Yes | `NULL` | Cleaned brand (e.g., `'Dalat Milk'`; `NULL` for generic placeholders like `'Việt Nam'`) |
| `barcode` | `TEXT` | `String(64)` | Yes | `NULL` | EAN-13/GTIN (`g:gtin`); non-unique (multiple providers/SKUs may share a barcode) |
| `source_category_raw` | `TEXT` | `String(120)` | Yes | `NULL` | Raw `g:google_product_category` (e.g., `'4258'`) |
| `source_url` | `TEXT` | `String(500)` | Yes | `NULL` | Validated `https://` `g:link` |
| `source_image_url` | `TEXT` | `String(500)` | Yes | `NULL` | Validated `https://` `g:image_link` (rendering gated by `OQ-13` / settings) |
| `description` | `TEXT` | `Text` | Yes | `NULL` | Raw `g:description` |
| `auto_category_id` | `INTEGER` | `Integer` | No | — | `FK -> categories(id) ON DELETE RESTRICT` |
| `manual_category_id` | `INTEGER` | `Integer` | Yes | `NULL` | `FK -> categories(id) ON DELETE RESTRICT` |
| `effective_category_id` | `INTEGER` | `Integer` | No | — | `FK -> categories(id) ON DELETE RESTRICT`, `CHECK (= COALESCE(manual_category_id, auto_category_id))` |
| `package_type` | `TEXT` | `String(32)` | No | `'unknown'` | `CHECK IN ('carton','pack','box','pouch','bottle','can','jar','bag','cup','unknown')` |
| `package_quantity` | `INTEGER` | `Integer` | Yes | `NULL` | `CHECK (> 0)`; e.g., `48` |
| `selling_unit` | `TEXT` | `String(32)` | No | `'unit'` | Display selling unit (e.g., `'thùng'`, `'lốc'`, `'hộp'`, `'bịch'`, `'kg'`, `'unit'`) |
| `measurement_dimension` | `TEXT` | `String(16)` | No | `'unknown'` | `CHECK IN ('volume','weight','count','unknown')` |
| `unit_volume_ml` | `REAL` | `Float` | Yes | `NULL` | `CHECK (> 0)`; single-unit volume in ml (e.g., `180.0`) |
| `unit_weight_g` | `REAL` | `Float` | Yes | `NULL` | `CHECK (> 0)`; single-unit weight in g (e.g., `100.0`) |
| `total_volume_ml` | `REAL` | `Float` | Yes | `NULL` | `CHECK (> 0)`; derived total selling-unit volume in ml (e.g., `8640.0`) |
| `total_weight_g` | `REAL` | `Float` | Yes | `NULL` | `CHECK (> 0)`; derived total selling-unit weight in g (e.g., `1284.0`) |
| `sugar_level` | `TEXT` | `String(32)` | No | `'unknown'` | `CHECK IN ('no_sugar','low_sugar','sweetened','unsweetened_pure','unknown')` |
| `flavor` | `TEXT` | `String(32)` | No | `'unknown'` | `CHECK IN ('plain','chocolate','strawberry','vanilla','fruit_other','unknown')` |
| `milk_processing` | `TEXT` | `String(32)` | No | `'unknown'` | `CHECK IN ('uht','pasteurized','organic','unknown')` |
| `extra_attributes_json` | `TEXT` | `Text` | Yes | `NULL` | `CHECK (NULL OR json_valid(...))`; rare future attributes only |
| `normalization_confidence` | `TEXT` | `String(16)` | No | `'unknown'` | `CHECK IN ('high','ambiguous','unknown')` |
| `normalization_version` | `TEXT` | `String(16)` | No | `'1.0'` | Rule engine version string |
| `reference_price_vnd` | `INTEGER` | `Integer` | Yes | `NULL` | `CHECK (>= 0)`; latest valid observed reference price (VND); `NULL` if unknown/new conflict |
| `reference_price_scope` | `TEXT` | `String(32)` | No | `'provider_default_feed'` | `CHECK IN ('provider_default_feed','branch_verified','unknown')` |
| `reference_store_code` | `TEXT` | `String(64)` | Yes | `NULL` | Raw feed `g:store_code` (`'01907506819954310833'`) |
| `reference_availability` | `TEXT` | `String(16)` | No | `'unknown'` | `CHECK IN ('in_stock','out_of_stock','unknown')` |
| `price_observed_at` | `TEXT` | `DateTime(timezone=True)` | Yes | `NULL` | Last time a valid reference price was observed (`OQ-12`) |
| `price_changed_at` | `TEXT` | `DateTime(timezone=True)` | Yes | `NULL` | Last time `reference_price_vnd` changed value (`OQ-12`) |
| `first_seen_at` | `TEXT` | `DateTime(timezone=True)` | No | — | First sync observing this product |
| `last_seen_at` | `TEXT` | `DateTime(timezone=True)` | No | — | Most recent sync observing this product (`OQ-04`) |
| `lifecycle_status` | `TEXT` | `String(16)` | No | `'ACTIVE'` | `CHECK IN ('ACTIVE','INACTIVE')` (`TQ-07`, independent of stock/freshness/feed visibility) |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Record (Verified Phase 02 Fixture `g:id=892001`):**
  `id=101, provider_id=1, source_product_id='892001', source_name='Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml', brand_raw='Dalat Milk (Việt Nam)', brand_normalized='Dalat Milk', barcode='8938503131923', source_category_raw='4258', auto_category_id=31, manual_category_id=NULL, effective_category_id=31, package_type='carton', package_quantity=48, selling_unit='thùng', measurement_dimension='volume', unit_volume_ml=180.0, total_volume_ml=8640.0, sugar_level='low_sugar', milk_processing='uht', normalization_confidence='high', reference_price_vnd=407000, reference_price_scope='provider_default_feed', reference_store_code='01907506819954310833', reference_availability='in_stock', lifecycle_status='active'`

---

## 6. `product_price_history`

- **Business Purpose:** Chronological log of actual observed reference price events (`initial` + `change`) with 12-month retention (`BD-05`, `OQ-06`).
- **Delete Behavior:** `product_id` and `sync_run_id` `ON DELETE RESTRICT`. Rows older than 12 months are pruned solely by the retention cleanup operation.
- **Related Requirements:** `BD-05`, `OQ-03`, `OQ-06`, `FR-06-05`, `FR-06-06`, `FR-08-08`, `BR-PRICE-05`, `BR-PRICE-06`, `BR-PRICE-11`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `product_id` | `INTEGER` | `Integer` | No | — | `FK -> products(id) ON DELETE RESTRICT` |
| `sync_run_id` | `INTEGER` | `Integer` | No | — | `FK -> sync_runs(id) ON DELETE RESTRICT` |
| `event_type` | `TEXT` | `String(16)` | No | — | `CHECK IN ('initial','change')` |
| `price_vnd` | `INTEGER` | `Integer` | No | — | `CHECK (>= 0)` |
| `previous_price_vnd` | `INTEGER` | `Integer` | Yes | `NULL` | `CHECK (NULL OR >= 0)`; must be `NULL` for `'initial'` and `!= price_vnd` for `'change'` |
| `source_store_code` | `TEXT` | `String(64)` | Yes | `NULL` | Raw feed `g:store_code` |
| `observed_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC observation timestamp |

- **Example Record:** `(1, 101, 1, 'initial', 407000, NULL, '01907506819954310833', '2026-12-11T03:07:23Z')`

---

## 7. `manual_branch_prices`

- **Business Purpose:** Stores user-entered branch-specific price overrides scoped to `(product_id, branch_id)`. Never overwritten by sync or auto-expired (`BD-01`, `OQ-05`).
- **Delete Behavior:** `product_id` and `branch_id` `ON DELETE RESTRICT`. User may explicitly delete a row via `DELETE /api/v1/products/{product_id}/manual-prices/{branch_id}`.
- **Related Requirements:** `BD-01`, `OQ-05`, `FR-06-03`, `FR-06-04`, `FR-06-10`, `BR-PRICE-01`–`04`, `BR-PRICE-10`, `BR-PRICE-12`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `product_id` | `INTEGER` | `Integer` | No | — | `FK -> products(id) ON DELETE RESTRICT`, `UQ(product_id, branch_id)` |
| `branch_id` | `INTEGER` | `Integer` | No | — | `FK -> branches(id) ON DELETE RESTRICT`, `UQ(product_id, branch_id)` |
| `price_vnd` | `INTEGER` | `Integer` | No | — | `CHECK (>= 0)` |
| `note` | `TEXT` | `String(200)` | Yes | `NULL` | `CHECK (NULL OR length(note) <= 200)` |
| `observed_at` | `TEXT` | `DateTime(timezone=True)` | No | — | Original user observation timestamp (used for 30-day stale indicator per `OQ-05`) |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Record:** `(1, 101, 1, 415000, 'Giá kệ tại GO! Nha Trang', '2026-12-11T04:00:00Z', '2026-12-11T04:00:00Z', '2026-12-11T04:00:00Z')`

---

## 8. `shopping_lists`

- **Business Purpose:** Personal shopping lists bound to one intended branch, tracking lifecycle `DRAFT -> SHOPPING -> COMPLETED` without budget limits (`BD-06`).
- **Delete Behavior:** `branch_id ON DELETE RESTRICT`. Deleting a `DRAFT` or `SHOPPING` list cascades to `shopping_list_items`; `COMPLETED` lists are protected against deletion in the application service (or archived; see [data-lifecycle.md](./data-lifecycle.md)).
- **Related Requirements:** `BD-06`, `OQ-09`, `FR-01-04`, `FR-01-05`, `FR-07-01`–`03`, `FR-07-10`–`12`, `BR-SHOP-01`, `BR-SHOP-09`, `BR-SHOP-10`, `BR-SHOP-14`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `name` | `TEXT` | `String(120)` | No | — | `CHECK (length(trim(name)) BETWEEN 1 AND 120)` |
| `branch_id` | `INTEGER` | `Integer` | No | — | `FK -> branches(id) ON DELETE RESTRICT` |
| `status` | `TEXT` | `String(16)` | No | `'DRAFT'` | `CHECK IN ('DRAFT','SHOPPING','COMPLETED')` |
| `started_at` | `TEXT` | `DateTime(timezone=True)` | Yes | `NULL` | Timestamp of first transition to `SHOPPING` |
| `completed_at` | `TEXT` | `DateTime(timezone=True)` | Yes | `NULL` | `CHECK (status != 'COMPLETED' OR completed_at IS NOT NULL)` |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Record:** `(1, 'Đi siêu thị cuối tuần – 14/12', 1, 'DRAFT', NULL, NULL, '2026-12-11T05:00:00Z', '2026-12-11T05:00:00Z')`

---

## 9. `shopping_list_items`

- **Business Purpose:** Line items (catalog or manually entered non-catalog) inside a shopping list, storing fixed-point quantities (`scale=1000`), immutable-on-sync price snapshots, and checklist collection status.
- **Delete Behavior:** `shopping_list_id ON DELETE CASCADE`; `product_id ON DELETE RESTRICT`.
- **Related Requirements:** `OQ-07`, `OQ-08`, `OQ-10`, `FR-07-04`–`09`, `FR-07-13`, `FR-07-14`, `BR-SHOP-02`–`08`, `BR-SHOP-11`–`13`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `shopping_list_id` | `INTEGER` | `Integer` | No | — | `FK -> shopping_lists(id) ON DELETE CASCADE` |
| `product_id` | `INTEGER` | `Integer` | Yes | `NULL` | `FK -> products(id) ON DELETE RESTRICT`; partial unique `(shopping_list_id, product_id) WHERE product_id IS NOT NULL` |
| `item_type` | `TEXT` | `String(16)` | No | — | `CHECK IN ('catalog','manual')`; paired with `product_id` nullability |
| `name_snapshot` | `TEXT` | `String(255)` | No | — | Preserved display name (`CHECK length(trim) BETWEEN 1 AND 255`) |
| `selling_unit_snapshot` | `TEXT` | `String(32)` | Yes | `NULL` | e.g., `'thùng'`, `'kg'`, `'bó'` |
| `packaging_snapshot` | `TEXT` | `String(120)` | Yes | `NULL` | e.g., `'Thùng 48 × 180ml'` |
| `quantity_mode` | `TEXT` | `String(16)` | No | `'packaged'` | `CHECK IN ('packaged','weight')`; enforces `quantity_scaled % 1000 = 0` when `'packaged'` |
| `quantity_scaled` | `INTEGER` | `Integer` | No | — | `CHECK (> 0 AND <= 100000000)` (scale = 1000; e.g., `1000` = 1, `500` = 0.5) |
| `estimated_unit_price_vnd` | `INTEGER` | `Integer` | Yes | `NULL` | `CHECK (NULL OR >= 0)`; `NULL` = unknown price |
| `price_source` | `TEXT` | `String(24)` | No | `'unknown'` | `CHECK IN ('manual_branch','reference','manual_item','unknown')` |
| `is_price_manually_edited` | `INTEGER` | `Boolean` | No | `0` | `CHECK IN (0, 1)`; skipped by default during price refresh (`OQ-10`) |
| `is_collected` | `INTEGER` | `Boolean` | No | `0` | `CHECK IN (0, 1)`; never reduces estimated total (`BR-SHOP-08`) |
| `sort_order` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Records:**
  - Catalog item: `(1, 1, 101, 'catalog', 'Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml', 'thùng', 'Thùng 48 × 180ml', 'packaged', 1000, 415000, 'manual_branch', 0, 0, 1, ...)`
  - Manual weight item: `(2, 1, NULL, 'manual', 'Thịt ba rọi', 'kg', NULL, 'weight', 500, 145000, 'manual_item', 1, 0, 2, ...)`

---

## 10. `sync_runs`

- **Business Purpose:** Audit log of every manual synchronization attempt, separating execution status from feed quality assessment (`OQ-04`) and tracking post-sync retention cleanup (`OQ-06`).
- **Delete Behavior:** `provider_id ON DELETE RESTRICT`. Referenced by `product_price_history` (`RESTRICT`) and `sync_conflicts` (`CASCADE`). Sync runs are retained indefinitely unless an explicit future retention policy is approved.
- **Related Requirements:** `BD-04`, `OQ-03`, `OQ-04`, `OQ-06`, `FR-01-02`, `FR-01-03`, `FR-08-01`, `FR-08-09`–`12`, `BR-SYNC-03`, `BR-SYNC-10`, `BR-SYNC-12`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `provider_id` | `INTEGER` | `Integer` | No | — | `FK -> providers(id) ON DELETE RESTRICT` |
| `trigger_type` | `TEXT` | `String(16)` | No | `'manual'` | `CHECK IN ('manual')` (`BD-04`) |
| `execution_status` | `TEXT` | `String(24)` | No | — | `CHECK IN ('RUNNING','SUCCESS','SUCCESS_WITH_WARNINGS','FAILED')`; partial unique `WHERE execution_status = 'RUNNING'` per provider |
| `feed_quality` | `TEXT` | `String(24)` | No | `'UNASSESSED'` | `CHECK IN ('UNASSESSED','VALID','SUSPICIOUS_COUNT','INVALID')` |
| `current_stage` | `TEXT` | `String(64)` | Yes | `NULL` | Live progress label (`FR-08-09`) |
| `started_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |
| `completed_at` | `TEXT` | `DateTime(timezone=True)` | Yes | `NULL` | ISO-8601 UTC |
| `source_http_status` | `INTEGER` | `Integer` | Yes | `NULL` | Primary feed HTTP status (e.g., `200`, `403`, `500`) |
| `source_payload_bytes` | `INTEGER` | `Integer` | Yes | `NULL` | `CHECK (NULL OR >= 0)` |
| `baseline_unique_count` | `INTEGER` | `Integer` | Yes | `NULL` | Prior comparable run's `unique_product_count` for 80% warning ratio |
| `raw_record_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `unique_product_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `duplicate_record_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `new_product_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `updated_product_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `price_change_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `conflict_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `missing_product_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `warning_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)` |
| `error_code` | `TEXT` | `String(64)` | Yes | `NULL` | Machine-readable failure code |
| `error_summary` | `TEXT` | `Text` | Yes | `NULL` | Human-readable diagnostic summary |
| `retention_deleted_count` | `INTEGER` | `Integer` | No | `0` | `CHECK (>= 0)`; history rows deleted in Tx 3 |
| `retention_status` | `TEXT` | `String(16)` | No | `'NOT_RUN'` | `CHECK IN ('NOT_RUN','COMPLETED','FAILED')` |

- **Example Record:** `(1, 1, 'manual', 'SUCCESS', 'VALID', 'completed', '2026-12-11T03:07:10Z', '2026-12-11T03:07:23Z', 200, 24431820, NULL, 12987, 11992, 995, 11992, 0, 11992, 0, 0, 0, NULL, NULL, 0, 'COMPLETED')`

---

## 11. `sync_conflicts`

- **Business Purpose:** Records unresolved duplicate source record conflicts detected during synchronization for transparent inspection (`OQ-03`, `BR-SYNC-13`).
- **Delete Behavior:** `sync_run_id ON DELETE CASCADE`; `provider_id ON DELETE RESTRICT`; `product_id ON DELETE SET NULL`.
- **Related Requirements:** `OQ-03`, `FR-08-06`, `FR-08-10`, `BR-SYNC-13`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | Auto | `PK` |
| `sync_run_id` | `INTEGER` | `Integer` | No | — | `FK -> sync_runs(id) ON DELETE CASCADE` |
| `provider_id` | `INTEGER` | `Integer` | No | — | `FK -> providers(id) ON DELETE RESTRICT` |
| `source_product_id` | `TEXT` | `String(64)` | No | — | Raw source `g:id` |
| `product_id` | `INTEGER` | `Integer` | Yes | `NULL` | `FK -> products(id) ON DELETE SET NULL` |
| `conflict_field` | `TEXT` | `String(64)` | No | — | e.g., `'reference_price_vnd'`, `'source_name'` |
| `conflicting_values_json` | `TEXT` | `Text` | No | — | Sorted JSON array of distinct observed values (`CHECK json_valid`) |
| `resolution_action` | `TEXT` | `String(32)` | No | — | `CHECK IN ('preserved_existing','set_unknown','merged_non_conflicting')` |
| `resolved_value` | `TEXT` | `Text` | Yes | `NULL` | Resulting persisted value (or `NULL` when `'set_unknown'`) |
| `created_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Record:** `(1, 2, 1, '892001', 101, 'reference_price_vnd', '[407000, 412000]', 'preserved_existing', '407000', '2026-12-12T03:10:00Z')`

---

## 12. `app_settings`

- **Business Purpose:** Single-row (`id = 1`) personal application preferences persisted in SQLite so desktop and mobile devices on the personal network share the same default intended branch and image display preference (`FR-02-03`, `SCR-08`, `OQ-13`).
- **Delete Behavior:** `default_branch_id ON DELETE SET NULL`. Single row is never deleted.
- **Related Requirements:** `FR-02-03`, `FR-03-03`, `OQ-13`, `SCR-08`.

| Column | SQLite Type | SQLAlchemy Type | Nullable | Default | Constraints / Keys |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | `Integer` | No | `1` | `PK`, `CHECK (id = 1)` |
| `default_branch_id` | `INTEGER` | `Integer` | Yes | `NULL` | `FK -> branches(id) ON DELETE SET NULL` |
| `show_remote_images` | `INTEGER` | `Boolean` | No | `0` | `CHECK IN (0, 1)`; defaults to `0` (`false`) per `OQ-13` |
| `default_catalog_sort` | `TEXT` | `String(32)` | No | `'relevance'` | `CHECK IN ('relevance','price_asc','price_desc','unit_price_liter_asc','unit_price_kg_asc','unit_price_unit_asc')` |
| `updated_at` | `TEXT` | `DateTime(timezone=True)` | No | — | ISO-8601 UTC |

- **Example Record:** `(1, 1, 0, 'relevance', '2026-12-11T03:15:00Z')`

---

## 13. `products_fts` (Virtual Table – SQLite FTS5)

- **Business Purpose:** Content-storing FTS5 full-text search index synchronized 1:1 with `products.id` (`rowid`) for Vietnamese accented and unaccented multi-keyword discovery. Full design in [search-design.md](./search-design.md).
- **Columns:** `rowid` (matches `products.id`), `name_raw` (original/cleaned Vietnamese), `name_folded` (diacritic-folded + `đ/Đ -> d` + typo-fixed), `brand_folded`, `category_folded` (effective category + parent names folded), `synonyms_folded` (curated retail synonyms).
- **Related Requirements:** `FR-05-01`, `FR-05-02`, `FR-05-03`, `BR-SEARCH-03`, `NFR-03`.
