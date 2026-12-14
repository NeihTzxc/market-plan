# Business Rules Specification – MarketPlan V1.0

**Document Version:** 1.1 (Approved Requirements Baseline)  
**Phase:** Phase 03 – Business Requirements & Functional Specification  
**Status:** **Approved by Product Owner** (`BD-01`..`BD-07` fixed; `OQ-01`..`OQ-13` resolved). Contains 52 business rules (`BR-*`).

---

## 1. Price Management Business Rules (`BR-PRICE-*`)

### 1.1 Distinct Price Concepts

MarketPlan strictly separates three business concepts that must never be conflated:

1. **Source Reference Price (`source_reference_price`):** The latest effective selling price observed from the external provider's public feed (e.g., GO! `/shopping-feed.xml` `g:price`). Associated with the product, provider, observation timestamp, and source store code (not verified for a specific user-selected branch).
2. **Manual Branch Price (`manual_branch_price`):** A user-entered override price associated with a specific `(product, branch)` pair (e.g., GO! Nha Trang shelf price verified by the user). Includes an entry/update timestamp and optional user note.
3. **Shopping List Item Estimated Price (`list_item_estimated_price`):** A point-in-time estimated unit selling price captured as a snapshot on a specific shopping list line item when added, or manually edited/explicitly refreshed by the user for that trip.

### 1.2 Price Resolution Priority (`BR-PRICE-10`)

When displaying the active estimated price for a product in the context of a selected intended branch, the system resolves prices strictly in this order:

```mermaid
flowchart LR
    A["Request Active Price (Product + Intended Branch)"] --> B{"Manual Branch Price exists?"}
    B -- "Yes" --> C["Use Manual Branch Price (Label: Giá tự nhập - Chi nhánh)"]
    B -- "No" --> D{"Latest Source Reference Price exists?"}
    D -- "Yes" --> E["Use Source Reference Price (Label: Giá tham khảo từ nguồn)"]
    D -- "No" --> F["Unknown Price (Label: Chưa rõ giá)"]
```

### 1.3 Price Rules Catalog

| Rule ID | Rule Name | Specification | Status | Source |
| --- | --- | --- | --- | --- |
| **BR-PRICE-01** | Integer VND Storage | All monetary values in VND (reference prices, manual branch prices, list item prices, estimated totals) must be stored as exact integers (`>= 0`, no floating-point currency storage). Normalized unit prices (VND/unit, VND/L, VND/kg) may be calculated dynamically or rounded to nearest integer VND for display. | Proposed (Required) | Module 06 |
| **BR-PRICE-02** | Manual Price Isolation | Entering, updating, or deleting a manual branch price must **never** overwrite, modify, or delete the stored source reference price. | Mandatory (`BD-01`) | BD-01, Module 06 |
| **BR-PRICE-03** | Branch Scoping of Manual Prices | Every manual price override is uniquely scoped to a `(product, supermarket_branch)` pair. Entering a manual price for GO! Nha Trang (`site_code=130`) must not affect GO! Đà Nẵng (`site_code=107`) or other branches. | Mandatory (`BD-01`) | BD-01, Module 06 |
| **BR-PRICE-04** | Sync Preservation of Manual Prices | Catalog synchronization must preserve all existing manual branch price overrides untouched. | Mandatory (`BD-01`) | BD-01, Module 06 |
| **BR-PRICE-05** | Observed Reference Price History | Price history records **only** actual observed source reference prices captured during successful synchronization runs, along with the observation timestamp. Manual branch price overrides and unresolved duplicate conflicts (`OQ-03`) must never create reference price history events. | Mandatory (`BD-05`, `OQ-03`) | BD-05, OQ-03, Module 06 |
| **BR-PRICE-06** | No Duplicate Unchanged Price History | During synchronization, if a product's newly observed reference price equals its immediately preceding recorded reference price, the system must **not** create a duplicate price-change history record (it updates `price_observed_at` without changing `price_changed_at`, per `OQ-12`). | Mandatory (`BD-05`, `OQ-12`) | BD-05, OQ-12, Module 06 |
| **BR-PRICE-07** | No Fabricated Regular or Promo Prices | Because GO!'s public feeds provide only a single effective selling price (`g:price`) and zero `g:sale_price` entries, the system must **never** invent, estimate, or display a fake "original/regular price", "promotional discount %", or "member price". | Mandatory (Phase 02) | Phase 02, Module 06 |
| **BR-PRICE-08** | No Fabricated Carton Prices | If a source provider does not list a carton SKU (e.g., standard Vinamilk 100% 180ml), the system must **never** fabricate a carton selling price by multiplying the single-unit or 4-pack price by package quantity. Phase 02 proved actual cartons are 4,400–5,400 VND cheaper than `pack_price × 12`. | Mandatory (Phase 02) | Phase 02, Module 06 |
| **BR-PRICE-09** | Reliable Unit Price Calculation | Normalized unit prices (`price_per_unit`, `price_per_liter`, `price_per_kg`) are calculated **only** when the active price is known (`> 0`) AND the required packaging/measurement attributes are extracted with high reliability (not `unknown` or `ambiguous`). Specifically: `price_per_unit` requires reliable `package_quantity > 0`; `price_per_liter` requires reliable `total_volume_ml > 0`; `price_per_kg` requires reliable `total_weight_g > 0`. | Approved | Phase 02, Module 06 |
| **BR-PRICE-10** | Deterministic Price Resolution Priority | Active price resolution strictly follows: (1) Manual branch price for selected intended branch -> (2) Latest source reference price -> (3) Unknown price (`null`). Every displayed price must visibly carry its provenance badge. | Mandatory (`BD-01`) | BD-01, Module 06 |
| **BR-PRICE-11** | 12-Month Reference Price History Retention | Reference price history is retained for **12 months** (not indefinitely). Retention cleanup must **never** delete the current reference price, manual branch prices, shopping list price snapshots, or completed shopping lists, and must not use cron jobs or scheduled workers (`BD-04`, `OQ-06`). | Approved (`OQ-06`) | OQ-06, Module 06 |
| **BR-PRICE-12** | Manual Branch Price Staleness Indicator | Manual branch price overrides never auto-expire or auto-delete; preserve the original observation timestamp (`observed_at`) and display a stale-price indicator after **30 days** (`OQ-05`). | Approved (`OQ-05`) | OQ-05, Module 06 |
| **BR-PRICE-13** | Reference Price Freshness & Timestamp Separation | Reference prices never auto-delete or invalidate due to age; display a stale reference price indicator after **7 days**. Distinctly track **price observation time** (`price_observed_at`), **price change time** (`price_changed_at`), and **synchronization time** (`OQ-12`). | Approved (`OQ-12`) | OQ-12, Module 06 |

---

## 2. Shopping Planner Business Rules (`BR-SHOP-*`)

### 2.1 Shopping List Lifecycle

```mermaid
stateDiagram-v2
    [*] --> DRAFT : "Create List (UC-10)"
    DRAFT --> SHOPPING : "Start Shopping / Check First Item (UC-15)"
    SHOPPING --> DRAFT : "Return to Planning (Optional)"
    SHOPPING --> COMPLETED : "Complete Shopping Trip (UC-16)"
    DRAFT --> COMPLETED : "Complete Directly (If all items ready)"
    COMPLETED --> [*] : "Read-Only Historical Snapshot (Can Duplicate via UC-17)"
```

### 2.2 Shopping Rules Catalog

| Rule ID | Rule Name | Specification | Status | Source |
| --- | --- | --- | --- | --- |
| **BR-SHOP-01** | Single Intended Branch per List | Every shopping list belongs to exactly one intended supermarket branch (e.g., GO! Nha Trang). Changing the list's branch does not silently overwrite existing item price snapshots; the user may explicitly trigger price refresh (`UC-14`). | Proposed (Required) | Module 07 |
| **BR-SHOP-02** | Positive Item Quantities | Every shopping list item must have a strictly positive quantity (`quantity > 0`). Zero or negative values are rejected by validation; to remove an item, the user uses the delete action. | Proposed (Required) | Module 07 |
| **BR-SHOP-03** | Quantity Refers to Selling Unit | Item quantity always counts the product's **selling unit** (e.g., `quantity = 2` for `Thùng 12 lốc 4 sữa Dalatmilk 180ml` means **2 cartons**, NOT 2 individual 180ml boxes). | Proposed (Required) | Module 07 |
| **BR-SHOP-04** | Estimated Total Formula | The list's estimated total equals `SUM(quantity × estimated_unit_price)` across all items with a known `estimated_unit_price`. Line subtotals and the list total are rounded to integer VND if fractional quantities are ever enabled (`OQ-07`). | Proposed (Required) | Module 07 |
| **BR-SHOP-05** | Price Snapshot on Add | When adding a catalog product to a shopping list, the system captures a snapshot of the resolved active price (per `BR-PRICE-10`) and its provenance at that moment into the shopping list item. | Proposed (Required) | Module 07 |
| **BR-SHOP-06** | Sync Never Mutates List Snapshots | Subsequent catalog synchronizations must **never** silently update or overwrite `estimated_unit_price` on any existing shopping list item (in `DRAFT`, `SHOPPING`, or `COMPLETED` lists). | Proposed (Required) | Module 07 |
| **BR-SHOP-07** | Explicit Price Refresh with Diff Visibility | On `DRAFT` or `SHOPPING` lists, the user may explicitly trigger "Refresh Prices" (`FR-07-14`, `UC-14`). The system compares current resolved prices against item snapshots, displays price changes before applying, **skips manually edited item prices by default** unless explicitly opted in (`OQ-10`), excludes manually entered non-catalog items, and never silently overwrites snapshots. | Approved (`OQ-10`) | OQ-10, Module 07 |
| **BR-SHOP-08** | Collected Status Preserves Estimated Total | Marking a shopping list item as collected (`checked`) tracks in-store checklist progress only; it must **never** subtract or reduce the list's total estimated cost. The UI may optionally display a secondary "Đã chọn vào giỏ" (collected subtotal) indicator alongside the unchanged total estimated cost. | Approved | Module 07 |
| **BR-SHOP-09** | Completed List Historical Immutability | Once a shopping list transitions to `COMPLETED`, its items, quantities, price snapshots, collected flags, and estimated total are frozen as a read-only historical record. Users can view (`FR-07-11`) or duplicate (`FR-07-12`) it into a new `DRAFT` list, but cannot mutate historical completed prices. | Approved | Module 07 |
| **BR-SHOP-10** | No Budget Limits or Financial Controls | Per `BD-06`, MarketPlan must **not** enforce budget ceilings, budget allocations, buffers, overspending warnings, receipt reconciliation, or expense accounting. | Mandatory (`BD-06`) | BD-06, Module 07 |
| **BR-SHOP-11** | Incomplete Estimated Total Disclosure | If one or more items in a shopping list have an unknown (`null`) estimated price, the estimated total displays the sum of all **priced** items accompanied by an explicit warning badge and count (e.g., *"Ước tính chưa đầy đủ – còn 2 sản phẩm chưa có giá"*). Unknown prices must **never** be silently treated as a confirmed `0 VND` price. | Approved | Module 07, Scenario G |
| **BR-SHOP-12** | Fixed-Point Quantity & Precision Validation | Store item quantities as fixed-point integers (`quantity_scaled`) with a system-wide scale of **1000** (supporting up to **3 decimal places** for weight-based quantities). Packaged products require whole selling-unit quantities (`quantity_scaled % 1000 == 0`). Weight-based products may use fractional quantities. Reject unsupported precision rather than silently truncating; never use floating-point monetary arithmetic (`OQ-07`). | Approved (`OQ-07`) | OQ-07, Module 07 |
| **BR-SHOP-13** | Duplicate Catalog Item Quantity Increment | Adding an existing catalog product to the same active shopping list increases its existing line item quantity instead of creating a duplicate catalog-product line, while preserving any existing manually edited item price (`OQ-08`). Manually entered non-catalog items (`product_id IS NULL`) are permitted as separate lines. | Approved (`OQ-08`) | OQ-08, Module 07 |
| **BR-SHOP-14** | Unchecked Items Confirmation on Completion | Completing a shopping list that still contains unchecked (`is_collected = false`) items must warn the user and require explicit confirmation before transitioning to `COMPLETED`, preserving historical collected/unchecked states (`OQ-09`). | Approved (`OQ-09`) | OQ-09, Module 07 |

---

## 3. Data Synchronization Business Rules (`BR-SYNC-*`)

### 3.1 Feed Quality & Execution Classification (`BR-SYNC-12`, `OQ-04`)

Every synchronization run separates **execution status** from **feed quality assessment**. A syntactically valid XML document with an acceptable product count does **not** prove feed completeness (`OQ-04`):

| Feed Quality Assessment | Conditions | Allowed Data Operations |
| --- | --- | --- |
| **Valid — No Anomaly Warning** | Required endpoints return HTTP `200`, XML/JSON parses cleanly, schema validation passes, and unique item count is `>= 80%` of the previous comparable source feed count (or first run with non-empty valid payload). | Upsert branches, deduplicate/merge products (row-order independently per `BR-SYNC-13`), update reference prices & availability for observed records, update `last_seen_at`, and record actual reference price changes. **Never** hard-delete missing products or infer `out_of_stock` from absence (`OQ-04`). |
| **Valid — Anomaly Warning (`SUSPICIOUS_COUNT`)** | Endpoints return HTTP `200` and XML/JSON is syntactically valid, **but** unique item count drops below the **80% anomaly warning threshold** relative to the previous comparable source feed count (or other structural anomaly). | Record prominent anomaly warning in `sync_runs`. **Do not** perform destructive catalog changes, **do not** mark absent products inactive or `out_of_stock`; preserve existing catalog data safely (`OQ-04`). |
| **Failed / Invalid Feed** | Network error, timeout, HTTP `401`/`403`/`429`/`5xx`, malformed/truncated XML, empty feed, or unauthorized source access (`OQ-13`). | Abort without committing catalog mutations; preserve 100% of existing catalog, prices, overrides, and lists unchanged; record run status as `FAILED` with error summary. |

### 3.2 Synchronization Rules Catalog

| Rule ID | Rule Name | Specification | Status | Source |
| --- | --- | --- | --- | --- |
| **BR-SYNC-01** | Explicit User Initiation | Synchronization starts **only** when triggered manually by the user via UI or API command. | Mandatory (`BD-04`) | BD-04, Module 08 |
| **BR-SYNC-02** | No Automatic Scheduling | No cron jobs, APScheduler triggers, timers, or automatic background polling may execute synchronization in V1.0. | Mandatory (`BD-04`) | BD-04, Module 08 |
| **BR-SYNC-03** | Single-Flight Concurrency Lock | Only one synchronization run may execute at a time per provider. Concurrent trigger requests while a run is `RUNNING` must be rejected cleanly (HTTP `409 Conflict` / UI disabled state showing active progress). | Proposed (Required) | Module 08 |
| **BR-SYNC-04** | Idempotent Processing | Running synchronization multiple times against the same unchanged source feed must produce the exact same database state, zero duplicate products, and zero duplicate price-history entries. | Proposed (Required) | Module 08 |
| **BR-SYNC-05** | Non-Destructive Failure Handling | Network errors, HTTP errors, malformed XML/JSON, or incomplete feeds must never delete, blank out, or corrupt existing stored products, categories, prices, or shopping lists. | Proposed (Required) | Module 08, Scenario E |
| **BR-SYNC-06** | Non-Destructive Handling of Missing Products | Products previously synced that disappear from a subsequent feed must **never** be hard-deleted and must **never** be inferred `out_of_stock` solely from absence. Maintain `last_seen_at` for source products; mark products inactive **only** when sufficient evidence exists or the user explicitly confirms (`OQ-04`). | Approved (`OQ-04`) | OQ-04, Module 08 |
| **BR-SYNC-07** | Preserve Manual Category Corrections | Synchronization must never overwrite a product's manual category (`manual_category_id`); it updates only `auto_category_id` (`FR-04-04`, `OQ-02`, Scenario H). | Approved (`OQ-02`) | OQ-02, Module 04, Module 08 |
| **BR-SYNC-08** | Preserve Manual Price Overrides | Synchronization must never modify or remove any user-entered manual branch price override (`BR-PRICE-04`). | Mandatory (`BD-01`) | BD-01, Module 08 |
| **BR-SYNC-09** | Preserve Shopping List Snapshots | Synchronization must never alter estimated prices or items on existing shopping lists (`BR-SHOP-06`, Scenario C). | Approved | Module 07, Module 08 |
| **BR-SYNC-10** | Mandatory Run Audit Record | Every synchronization attempt must persist an audit log recording provider, trigger type, start/end timestamps, execution status, feed quality assessment, fetched/unique/duplicate/created/updated/conflict/missing/warning counts, price changes recorded, and error summary. | Approved | Module 08 |
| **BR-SYNC-11** | Respect Source Access & Usage Restrictions | Synchronization must use only permitted interfaces with a descriptive `User-Agent`, conservative spacing, and immediate abort on HTTP `401`, `403`, or `429`. Never bypass auth, signing, CAPTCHAs, or anti-bot controls, and ignore synthetic `g:quantity` values (`[18..68]`). **Production live synchronization remains disabled until `OQ-13` source usage authorization is confirmed.** | Mandatory (Phase 02, `OQ-13`) | Phase 02, OQ-13, Module 08 |
| **BR-SYNC-12** | Anomaly Warning Guard (80% Threshold) | The 80% threshold relative to the previous comparable source feed count is an **anomaly warning threshold only** and does not prove feed completeness. Failed or suspicious feeds must never cause destructive catalog changes (`OQ-04`, Scenario E). | Approved (`OQ-04`) | OQ-04, Module 08, Scenario E |
| **BR-SYNC-13** | Deterministic Row-Order-Independent Duplicate Conflict Resolution | Deduplicate identical source records and merge compatible non-conflicting fields without relying on XML row ordering (`first-seen` is prohibited). When duplicate records for the same product have conflicting prices: preserve the previously observed valid price for existing products, or assign `Unknown` (`null`) for new products; preserve previously valid values for other conflicting fields; log conflicts for inspection; never create false price history events (`OQ-03`). | Approved (`OQ-03`) | OQ-03, Module 08, Scenario J |

---

## 4. Category, Provider & Search Business Rules

| Rule ID | Domain | Rule Name | Specification | Status |
| --- | --- | --- | --- | --- |
| **BR-CAT-01** | Category | Taxonomy Independent of Packaging | Internal categories classify **what the product is** (e.g., `Sữa & Chế phẩm sữa -> Sữa tươi`), never packaging format, quantity, volume, weight, brand, or sugar level. | Mandatory (`BD-03`) |
| **BR-CAT-02** | Category | Preserve Original Source Category | Original source category identifiers/names (e.g., GO! `google_product_category=4258`, slug `sua-cac-loai`) must always be stored separately from internal categories and updated by sync without altering manual internal categorizations. | Mandatory (`BD-03`) |
| **BR-CAT-03** | Category | Manual Classification Precedence & Reset | User manual recategorization (`manual_category_id`) always takes precedence over automatic classification (`auto_category_id`) unless the user explicitly invokes **Reset to Auto** (clearing `manual_category_id`). Both values are stored independently (`OQ-02`). | Approved (`OQ-02`) |
| **BR-CAT-04** | Category | Uncategorized Fallback | Any product that cannot be confidently matched by deterministic rules or source-category mapping is assigned to `Chưa phân loại` (Uncategorized) rather than forced into a wrong category. | Approved |
| **BR-CAT-05** | Category | Deterministic Normalization Only | Classification and packaging extraction use deterministic rule-based logic (regex, keyword dictionaries, negative exclusions) — never AI/LLM inference. | Mandatory (Stack Rules) |
| **BR-CAT-06** | Category | Cycle-Free Self-Referencing Hierarchy | Internal categories support arbitrary hierarchy depth via nullable self-referencing `parent_id` (seeded initially with 2 levels) without Nested Set or Closure Table models. Circular parent-child relationships (self-parenting or ancestor cycles) must be rejected (`OQ-01`). | Approved (`OQ-01`) |
| **BR-PROV-01** | Provider | Price & Availability Provenance Transparency | Selecting an intended shopping branch (e.g., GO! Nha Trang) must visibly state that public feed reference prices and availability are **not verified for that branch**, unless a manual branch price override exists. | Mandatory (`BD-01`) |
| **BR-PROV-02** | Provider | No Unverified Store Inference | The system must not label the single public feed `g:store_code` (`01907506819954310833`) as a verified GO! branch name (e.g., do not claim it is officially verified as GO! An Lạc). Display it neutrally as *"Nguồn dữ liệu công khai GO! (giá tham khảo)"*. | Mandatory (Phase 02) |
| **BR-PROV-03** | Provider | Extensible Provider Contract | All GO!-specific HTTP fetching, XML parsing, and field mapping must remain isolated behind a provider adapter boundary (`backend/app/providers/go_market/`) without leaking GO!-specific field names into core domain logic. | Mandatory (`BD-07`) |
| **BR-SEARCH-01** | Search | Unknown Attributes Excluded from Strict Filters | When a user applies a structured filter (e.g., `Loại đóng gói = Thùng`, `Dung tích = 180ml`), products with `unknown`/`null` for that attribute must **not** appear in the filtered results. | Proposed (Required) |
| **BR-SEARCH-02** | Search | Comparable Unit Price Sorting | Sorting by `Giá / lít` includes only products with reliable `total_volume_ml > 0` (placing items without volume at the end or excluding them with a clear note); sorting by `Giá / kg` includes only products with reliable `total_weight_g > 0`. Never compare VND/L directly against VND/kg in the same sort metric. | Proposed (Required) |
| **BR-SEARCH-03** | Search | Vietnamese Diacritic-Insensitive & Multi-Token Search | Free-text search must match both accented (`sữa tươi không đường`) and unaccented (`sua tuoi khong duong`) Vietnamese queries across product name, brand, and normalized synonyms using multi-token matching. | Proposed (Required) |
