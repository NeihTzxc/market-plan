# Functional Specification – MarketPlan V1.0

**Document Version:** 1.1 (Approved Requirements Baseline)  
**Phase:** Phase 03 – Business Requirements & Functional Specification  
**Total Functional Requirements:** 81 across 8 Modules  
**Status:** **Approved by Product Owner** (`BD-01`..`BD-07` fixed; `OQ-01`..`OQ-13` resolved).

---

## 1. Functional Modules Overview

```mermaid
flowchart TD
    M1["Module 01: Dashboard"]
    M2["Module 02: Supermarket Provider"]
    M3["Module 03: Product Catalog"]
    M4["Module 04: Category Management"]
    M5["Module 05: Search & Advanced Filtering"]
    M6["Module 06: Price Management"]
    M7["Module 07: Shopping Planner"]
    M8["Module 08: Data Synchronization"]

    M8 --> M2
    M8 --> M3
    M8 --> M4
    M8 --> M6
    M4 --> M5
    M3 --> M5
    M6 --> M3
    M2 --> M6
    M2 --> M7
    M3 --> M7
    M6 --> M7
    M1 --> M3
    M1 --> M7
    M1 --> M8
```

---

## 2. Detailed Functional Requirements by Module

### Module 01 – Dashboard (7 Requirements)

| ID | Priority | Requirement | Detailed Functional Behavior |
| --- | --- | --- | --- |
| **FR-01-01** | Must Have | Display total product count | Display the total count of active synced catalog products (excluding hard-deleted records, optionally noting missing-from-latest-feed items separately). |
| **FR-01-02** | Must Have | Display last synchronization time | Display the completion timestamp (in local Asia/Ho_Chi_Minh timezone) of the latest synchronization run, or *"Chưa đồng bộ"* if no run has succeeded. |
| **FR-01-03** | Must Have | Display synchronization status | Display the status badge (`Thành công`, `Đang đồng bộ`, `Một phần`, `Thất bại`, `Chưa đồng bộ`) of the most recent sync run. |
| **FR-01-04** | Must Have | Display active shopping lists | Display currently active (`DRAFT` and `SHOPPING`) shopping lists with intended branch name, item count, and collected progress. |
| **FR-01-05** | Must Have | Display estimated shopping cost | Display the estimated total cost (in integer VND) for each active shopping list, explicitly flagging incomplete totals if any item has an unknown price (`BR-SHOP-11`). Never display budget caps or overspending warnings (`BD-06`). |
| **FR-01-06** | Should Have | Provide quick access to product categories | Render consumer-friendly shortcut cards/chips for top internal Level 1 & high-frequency Level 2 categories (e.g., `Sữa tươi`, `Thịt, Cá, Trứng`, `Rau củ & Trái cây`) linking directly to filtered catalog views. |
| **FR-01-07** | Must Have | Provide a manual synchronization action | Provide an explicit *"Đồng bộ dữ liệu"* trigger button (disabled while a sync run is in progress per `BR-SYNC-03`) that initiates manual GO! synchronization (`BD-04`). |

---

### Module 02 – Supermarket Provider (6 Requirements)

| ID | Priority | Requirement | Detailed Functional Behavior |
| --- | --- | --- | --- |
| **FR-02-01** | Must Have | Support GO! Vietnam | Integrate GO! Vietnam (`sieuthi-go.vn`) as the active V1.0 supermarket provider (`BD-07`) via an isolated provider adapter (`BR-PROV-03`). |
| **FR-02-02** | Must Have | Display supermarket branches | Display all synced GO! branches (~45 branches from `/api/store-get-list-store`) with branch name, address, opening hours, and region/type (`GO!`, `Big C`, `mini go!`). |
| **FR-02-03** | Must Have | Allow selection of the intended shopping branch | Allow the user to select a default intended shopping branch (e.g., **GO! Nha Trang**, `storeID=18`, `site_code=130`) used for resolving manual branch price overrides and defaulting new shopping lists. |
| **FR-02-04** | Must Have | Display product data source | Display the provider identity (`GO! Vietnam`) and source feed origin on product details and sync screens. |
| **FR-02-05** | Must Have | Display price scope and provenance | Clearly label every displayed price as either *"Giá tự nhập – [Tên chi nhánh]"* (manual branch override) or *"Giá tham khảo từ nguồn công khai GO!"* (reference price), explicitly stating that reference prices and availability are **not verified for the selected branch** (`BD-01`, `BR-PROV-01`, `BR-PROV-02`). |
| **FR-02-06** | Must Have | Support future provider extensibility | Maintain provider-agnostic domain contracts so future retailers (e.g., Bách Hóa Xanh, Lotte Mart, WinMart) can be added without breaking core catalog, pricing, or shopping list modules (`BD-07`). |

---

### Module 03 – Product Catalog (11 Requirements)

| ID | Priority | Requirement | Detailed Functional Behavior |
| --- | --- | --- | --- |
| **FR-03-01** | Must Have | Display product listing | Render paginated product cards/rows showing title, thumbnail (if permitted), active resolved price + provenance badge, packaging badge (e.g., `Thùng 48 × 180ml`), normalized unit price (`VND/L` or `VND/kg`), reference availability badge, and quick "Add to List" action. |
| **FR-03-02** | Must Have | Display product details | Display complete product metadata: original title, internal & source categories, brand, barcode, description, normalized packaging/measurements, active & reference prices, manual branch price controls, price history chart/table, and official link. |
| **FR-03-03** | Should Have | Display product images where permitted | Render product thumbnail/image URLs from the source feed only where compliant with usage permissions (`OQ-13`), falling back gracefully to a clean category placeholder icon on load failure or if image display is disabled. |
| **FR-03-04** | Must Have | Display brand information | Display source brand (e.g., `Dalat Milk (Việt Nam)`), handling generic source placeholders (`Siêu Thị GO!`, `Việt Nam`) cleanly without inventing brands. |
| **FR-03-05** | Must Have | Display barcode | Display EAN-13/GTIN barcode (`g:gtin`, e.g., `8938503131923`) when available, or *"Chưa rõ"* if absent. |
| **FR-03-06** | Must Have | Display reference selling price | Always display the latest source reference price alongside its observation timestamp (`FR-06-01`, `FR-06-02`), never fabricating regular/promotional splits (`BR-PRICE-07`). |
| **FR-03-07** | Must Have | Display packaging information | Display extracted `package_type` (e.g., `Thùng`, `Lốc/Lô`, `Hộp`, `Bịch`, `Chai`, `Lon`) and `package_quantity` (e.g., `48 đơn vị`), or *"Chưa xác định"* when unknown/ambiguous. |
| **FR-03-08** | Must Have | Display volume and weight information | Display `unit_volume_ml` / `total_volume_ml` (formatted cleanly as `180ml` / `8,64 lít`) or `unit_weight_g` / `total_weight_g` (formatted as `500g` / `1,284 kg`) when reliably extracted; otherwise omit or display *"Chưa xác định"*. |
| **FR-03-09** | Must Have | Display normalized unit prices | Display `Giá / đơn vị`, `Giá / lít`, and/or `Giá / kg` computed from the active resolved price whenever packaging/measurement confidence is high (`BR-PRICE-09`). |
| **FR-03-10** | Must Have | Provide the official product page link | Provide an external link (`target="_blank" rel="noopener noreferrer"`) to the official GO! product URL (`g:link`) so the user can verify live details directly on `sieuthi-go.vn`. |
| **FR-03-11** | Must Have | Add products to shopping lists | Allow adding a product directly from the catalog list or detail page to an existing `DRAFT`/`SHOPPING` list (or creating a new list inline) with chosen selling-unit quantity (`BR-SHOP-03`, `BR-SHOP-05`). |

---

### Module 04 – Category Management (7 Requirements)

| ID | Priority | Requirement | Detailed Functional Behavior |
| --- | --- | --- | --- |
| **FR-04-01** | Must Have | Support hierarchical internal categories | Support a cycle-free self-referencing `parent_id` internal category tree (seeded initially with 2 levels in [product-taxonomy.md](./product-taxonomy.md)) with Vietnamese display names, stable codes/slugs, and sort order (`BD-03`, `OQ-01`, `BR-CAT-06`). |
| **FR-04-02** | Must Have | Map source categories to internal categories | Maintain explicit default mappings from provider source categories (e.g., GO!'s 28 top-level categories / 25 `google_product_category` IDs) to internal categories. |
| **FR-04-03** | Must Have | Support deterministic rule-based classification | Execute ordered deterministic rules (exclusions -> re-routing -> positive subtype rules) to classify products accurately (e.g., mapping Dalatmilk/Vinamilk/NutiMilk/TH cartons to `Sữa tươi` even when `"tươi"` is omitted) without AI/LLM (`BR-CAT-05`). |
| **FR-04-04** | Must Have | Support manual product recategorization | Allow the user to manually reassign any product's internal category (`manual_category_id`) from product details or category management, taking precedence over `auto_category_id`, and support explicit **Reset to Auto** (`OQ-02`, `BR-CAT-03`, `BR-SYNC-07`, Scenario H). |
| **FR-04-05** | Must Have | Support uncategorized products | Provide a dedicated `Chưa phân loại` (`CAT-00`) bucket and filter so unmatched products remain discoverable and easy to manually recategorize (`BR-CAT-04`). |
| **FR-04-06** | Should Have | Support internal category management | Allow the user to create, rename, reorder, and deactivate/merge custom internal categories (while preventing deletion of categories still referenced without reassignment, and protecting system `Chưa phân loại`). |
| **FR-04-07** | Must Have | Preserve original source category information | Store and display the original provider category metadata (`google_product_category`, GO! category slug/name when available) separately from the internal category (`BD-03`, `BR-CAT-02`). |

---

### Module 05 – Search & Advanced Filtering (14 Requirements)

| ID | Priority | Requirement | Detailed Functional Behavior |
| --- | --- | --- | --- |
| **FR-05-01** | Must Have | Search by product name | Full-text search across normalized product titles (and brand/synonyms) powered by SQLite FTS5. |
| **FR-05-02** | Must Have | Support Vietnamese accented and unaccented search | Match both accented (`sữa tươi không đường`) and unaccented (`sua tuoi khong duong`, `thung sua`) queries identically by indexing diacritic-folded tokens alongside original Vietnamese text (`BR-SEARCH-03`). |
| **FR-05-03** | Must Have | Support multi-keyword search | Tokenize whitespace-separated keywords using conjunctive (`AND`) matching across token positions (order-independent, so `"sữa thùng 180ml"` matches `"Thùng 48 sữa NutiMilk không đường 180ml"`). |
| **FR-05-04** | Must Have | Search by barcode | Exact (and optional prefix) lookup by numeric EAN-13/GTIN barcode (`8938503131923`) via the search bar or dedicated barcode filter. |
| **FR-05-05** | Must Have | Filter by category | Filter catalog by any Level 1 internal category (automatically including all child Level 2 subcategories) or specific Level 2 subcategory (e.g., `Sữa tươi`) or `Chưa phân loại`. |
| **FR-05-06** | Must Have | Filter by brand | Multi-select filter by normalized brand (e.g., `Vinamilk`, `Dalat Milk`, `TH true Milk`, `NutiMilk`). |
| **FR-05-07** | Must Have | Filter by packaging type | Filter by normalized `package_type` (`Thùng` / `carton`, `Lốc/Lô` / `pack`, `Hộp` / `box`, `Bịch/Túi` / `pouch`, `Chai` / `bottle`, `Lon` / `can`, etc.). Products with `unknown` packaging are excluded when a specific packaging filter is active (`BR-SEARCH-01`). |
| **FR-05-08** | Must Have | Filter by volume and weight | Filter by unit volume (e.g., `110ml`, `180ml`, `220ml`, `1L` or min–max ml range) and/or unit weight (min–max g range). |
| **FR-05-09** | Must Have | Filter by price range | Filter by active resolved selling price (`min_price_vnd` – `max_price_vnd`) in the context of the currently selected intended branch. |
| **FR-05-10** | Must Have | Filter by reference availability | Toggle/filter by source reference availability (`Còn hàng (tham khảo)` vs `Hết hàng (tham khảo)` vs `Tất cả`), visibly labeled as reference availability (`BR-PROV-01`). |
| **FR-05-11** | Must Have | Sort by selling price | Sort results ascending or descending by active resolved selling price (placing unknown-price items last). |
| **FR-05-12** | Must Have | Sort by normalized unit price | Sort results ascending or descending by `Giá / lít`, `Giá / kg`, or `Giá / đơn vị`, operating strictly over products with comparable reliable units (`BR-PRICE-09`, `BR-SEARCH-02`). |
| **FR-05-13** | Must Have | Support pagination | Paginate search and catalog results (e.g., 24 or 30 items per page) with total match count, current page, and total pages. |
| **FR-05-14** | Should Have | Support category-specific product attributes | Expose relevant dynamic attribute facets when a category is selected — for example, under `Sữa & Chế phẩm sữa`, filter by `Độ ngọt` (`Không đường`, `Ít đường`, `Có đường`, `Nguyên chất`) and `Hương vị`. |

#### Expected Search & Filtering Behavior Specification (SQLite FTS5 + Structured Filters)

1. **Vietnamese Diacritic Handling:** Maintain a diacritic-folded shadow field (`đ/Đ -> d`, Unicode NFKD mark stripping, lowercasing) indexed in SQLite FTS5 alongside raw Vietnamese text. Also normalize known retail spacing typos at index time (e.g., `khôngđường -> không đường`, `hộp100g -> hộp 100g`).
2. **Multi-Keyword Matching:** Split user query into whitespace tokens; apply `AND` semantics across indexed name, brand, internal category keywords, and synonym tokens. Order of words does not affect recall.
3. **Product Synonyms:** Maintain a small curated Vietnamese retail synonym dictionary at index/query normalization time (e.g., `lốc <-> lô`, `lít <-> l <-> lit`, `thùng <-> thung`, `bịch <-> túi`, `stt -> sữa tươi tiệt trùng`, `không đường <-> ko đường`).
4. **Category-Based Discovery (Primary Acceptance Scenario):** Selecting `Sữa & Chế phẩm sữa -> Sữa tươi` + `Loại đóng gói = Thùng` returns all products classified in `Sữa tươi` with `package_type = carton` (including `Thùng 12 lốc 4 Sữa Dalatmilk không đường 180ml`, `Thùng 12 lô 4 sữa Vinamilk Green Farm 100% không đường 180ml`, `Thùng 48 sữa NutiMilk không đường 180ml`, and `Thùng 48 sữa bịch TH true Milk ít đường 220ml`), **even though none of those titles contain the word `"tươi"`** (Scenario A).
5. **Unknown Attribute Handling:** Unknown attributes (`unknown` / `null`) never match positive attribute filters (`BR-SEARCH-01`), preventing false positives in filtered comparisons. Products with unknown attributes remain findable via text search, category browsing, or an optional *"Bao gồm sản phẩm chưa rõ quy cách"* view.
6. **Combined Filter Behavior:** All active facets combine via logical `AND` across different filter groups (Category `AND` Brand `AND` Packaging `AND` Volume `AND` Price Range `AND` Availability `AND` Text Query), and logical `OR` within a multi-select facet (e.g., Brand = `Vinamilk` `OR` `Dalat Milk`).
7. **Empty Search Results:** Display a helpful Vietnamese empty state (*"Không tìm thấy sản phẩm phù hợp"*) showing currently active filters with a one-click *"Xóa bộ lọc"* (Reset Filters) action.
8. **Unit Price Sorting for Comparable Units:** `Giá / lít` sorts only items with reliable `total_volume_ml > 0` (non-volume or ambiguous items appear after priced comparable items or are excluded with a visible note); `Giá / kg` sorts only items with reliable `total_weight_g > 0`. Volume and weight items are never intermingled in a single unit-price sort (`BR-SEARCH-02`).

---

### Module 06 – Price Management (10 Requirements)

| ID | Priority | Requirement | Detailed Functional Behavior |
| --- | --- | --- | --- |
| **FR-06-01** | Must Have | Display the latest reference price | Display the most recently synced integer VND reference price (`g:price`), clearly labeled as reference data. |
| **FR-06-02** | Must Have | Display the price observation timestamp | Display when the latest reference price was last observed (`price_observed_at`), distinct from when it last changed (`price_changed_at`) and when the sync ran, with a stale reference price indicator after **7 days** (`OQ-12`, `BR-PRICE-13`). |
| **FR-06-03** | Must Have | Support manual branch-specific price overrides | Allow entering/updating an integer VND price override (plus optional short note) scoped to `(product, selected_branch)` without altering the source reference price; preserve original observation timestamp and display a stale indicator after **30 days** without auto-expiring (`BR-PRICE-01`..`04`, `BR-PRICE-12`, `OQ-05`, Scenario B). |
| **FR-06-04** | Must Have | Allow removal of manual price overrides | Allow deleting a manual branch price override so the product immediately reverts to resolving its latest reference price (or unknown if none exists). |
| **FR-06-05** | Must Have | Maintain observed reference price change history | Automatically append a history entry whenever a successful sync observes a valid reference price different from the previously recorded reference price (never from unresolved duplicate conflicts), retaining history for **12 months** without deleting current reference prices, manual prices, or shopping list snapshots (`BD-05`, `OQ-03`, `OQ-06`, `BR-PRICE-05`, `BR-PRICE-06`, `BR-PRICE-11`, Scenario D). |
| **FR-06-06** | Must Have | Display price history | Display the chronological history of observed reference prices (date, observed price, delta vs. previous price) on the Product Details screen (`SCR-03`). |
| **FR-06-07** | Must Have | Calculate price per individual unit | Compute `active_price / package_quantity` when `package_quantity > 1` and extraction confidence is reliable (`BR-PRICE-09`). |
| **FR-06-08** | Must Have | Calculate price per liter | Compute `active_price / (total_volume_ml / 1000)` when `total_volume_ml > 0` and reliable (`BR-PRICE-09`). |
| **FR-06-09** | Must Have | Calculate price per kilogram | Compute `active_price / (total_weight_g / 1000)` when `total_weight_g > 0` and reliable (`BR-PRICE-09`). |
| **FR-06-10** | Must Have | Distinguish reference and manually entered prices | Visually distinguish manual branch overrides from reference source prices via dedicated badges, colors/icons, and tooltips across catalog, details, and shopping lists (`BR-PRICE-10`). |

---

### Module 07 – Shopping Planner (14 Requirements)

| ID | Priority | Requirement | Detailed Functional Behavior |
| --- | --- | --- | --- |
| **FR-07-01** | Must Have | Create shopping lists | Create a new shopping list in `DRAFT` status. |
| **FR-07-02** | Must Have | Assign shopping list names | Assign and edit a human-readable Vietnamese name (e.g., *"Đi siêu thị cuối tuần – 14/12"*). |
| **FR-07-03** | Must Have | Select the intended supermarket branch | Bind each shopping list to one intended supermarket branch (`BR-SHOP-01`, defaulting to the user's preferred branch from Settings). |
| **FR-07-04** | Must Have | Add catalog products | Add catalog products to a `DRAFT` or `SHOPPING` list, capturing a snapshot of the resolved active price and provenance (`BR-SHOP-05`). Re-adding an existing catalog product to the same list increments its quantity and preserves any manually edited item price (`OQ-08`, `BR-SHOP-13`). |
| **FR-07-05** | Must Have | Update product quantities | Adjust item quantities (`quantity_scaled > 0`, scale `1000`, whole units for packaged products, up to 3 decimals for weight-based products, rejecting unsupported precision per `OQ-07`, `BR-SHOP-02`, `BR-SHOP-03`, `BR-SHOP-12`) with immediate recalculation of line subtotal and list estimated total (`BR-SHOP-04`, Scenario F). |
| **FR-07-06** | Must Have | Remove shopping list items | Remove any item from a `DRAFT` or `SHOPPING` list with immediate recalculation of the estimated total. |
| **FR-07-07** | Must Have | Adjust individual estimated item prices | Allow editing the estimated unit price directly on a shopping list line item (e.g., for an in-store shelf price or manual item) without mutating the catalog's source reference price. |
| **FR-07-08** | Must Have | Calculate total estimated cost | Continuously compute `SUM(quantity × estimated_unit_price)` across all priced items (`BR-SHOP-04`). When any item lacks an estimated price, display an explicit incomplete-total notice with count of unpriced items (`BR-SHOP-11`, Scenario G). No budget limits or overspending alerts (`BD-06`, `BR-SHOP-10`). |
| **FR-07-09** | Must Have | Mark products as collected | Toggle collected/checked status per item while shopping in-store (`DRAFT -> SHOPPING`). Toggling collected status must never reduce the total estimated cost (`BR-SHOP-08`, Scenario F). |
| **FR-07-10** | Must Have | Complete shopping lists | Transition a list to `COMPLETED`, freezing it as a read-only historical record (`BR-SHOP-09`). If unchecked items remain, warn the user and require explicit confirmation before completing (`OQ-09`, `BR-SHOP-14`). |
| **FR-07-11** | Should Have | View previous shopping lists | View historical `COMPLETED` lists with date, intended branch, item snapshots, collected states, and final estimated total. |
| **FR-07-12** | Could Have | Duplicate previous shopping lists | Duplicate any existing or `COMPLETED` list into a new `DRAFT` list, resetting all `collected` flags to unchecked and capturing fresh resolved active prices for catalog items (while keeping manual items' last entered prices/nulls). |
| **FR-07-13** | Should Have | Support manually entered items outside the product catalog | Allow adding free-text items not present in GO!'s catalog (name, fixed-point quantity with scale `1000` supporting up to 3 decimals for weight-based items, optional unit label such as `kg`/`bó`/`gói`, optional estimated price in VND). Separate duplicate lines are allowed for manual items (`OQ-08`). If price is omitted, mark price as unknown and flag estimated total as incomplete (`BR-SHOP-11`). |
| **FR-07-14** | Must Have | Explicitly refresh shopping list prices | Provide a manual *"Cập nhật giá mới nhất"* action on `DRAFT`/`SHOPPING` lists that compares item snapshots against current resolved prices for the list's branch, displays price changes before applying, **skips manually edited item prices by default**, and applies updates only on explicit confirmation (`BR-SHOP-06`, `BR-SHOP-07`, `OQ-10`, Scenario C). |

---

### Module 08 – Data Synchronization (12 Requirements)

| ID | Priority | Requirement | Detailed Functional Behavior |
| --- | --- | --- | --- |
| **FR-08-01** | Must Have | Start synchronization manually | Provide an explicit manual trigger to run GO! Vietnam synchronization (`BD-04`, `BR-SYNC-01`, `BR-SYNC-02`). Reject concurrent triggers with `409 Conflict` (`BR-SYNC-03`). |
| **FR-08-02** | Must Have | Synchronize supermarket branches | Fetch `/api/store-get-list-store` and upsert all GO! branch records (`storeID`, `site_code`, name, address, hours, coordinates). |
| **FR-08-03** | Must Have | Synchronize product catalog | Fetch `/shopping-feed.xml`, validate XML completeness (`BR-SYNC-12`), and upsert product metadata (title, brand, barcode, URL, image URL, description, source category, source store code). |
| **FR-08-04** | Must Have | Synchronize reference prices | Parse integer VND `g:price` from `/shopping-feed.xml` and update each product's latest reference price and observation timestamp without modifying manual branch overrides (`BR-SYNC-08`) or shopping list snapshots (`BR-SYNC-09`). |
| **FR-08-05** | Must Have | Synchronize reference availability | Fetch `/feeds/local-inventory.xml` and update boolean `in_stock` / `out_of_stock` reference availability while explicitly discarding synthetic random `g:quantity` values (`BR-SYNC-11`). |
| **FR-08-06** | Must Have | Deduplicate source records | Deduplicate identical raw XML feed entries by `(provider_id, source_product_id)` (~995 duplicate rows observed in Phase 02), merge compatible non-conflicting fields, resolve conflicts in a **row-order-independent** manner (preserving previously observed valid prices/fields or assigning `Unknown` for new conflicting products), and record unresolved conflicts for inspection (`OQ-03`, `BR-SYNC-13`). |
| **FR-08-07** | Must Have | Normalize product information | Run deterministic rule-based packaging extraction (`package_type`, `package_quantity`, volume, weight), category-specific attribute extraction, Vietnamese diacritic-folded search fields, and auto-classification (`auto_category_id` only, never overwriting `manual_category_id` per `OQ-02`, `BR-SYNC-07`). |
| **FR-08-08** | Must Have | Record price changes | Compare newly observed valid reference prices against prior recorded reference prices and insert price-history rows strictly on actual changes (never from unresolved duplicate conflicts), applying 12-month retention policy (`OQ-03`, `OQ-06`, `BR-PRICE-05`, `BR-PRICE-06`, `BR-PRICE-11`). |
| **FR-08-09** | Must Have | Display synchronization progress | Display live step-by-step progress while a manual sync run executes (e.g., *Đang tải danh sách chi nhánh -> Đang tải danh mục sản phẩm -> Đang xử lý & chuẩn hóa -> Hoàn tất*). |
| **FR-08-10** | Must Have | Display synchronization results | Display run outcome summary: status, duration, branches synced, raw vs. deduplicated products, newly added, updated, missing-from-feed count, price changes recorded, and any warning/error details. |
| **FR-08-11** | Should Have | Maintain synchronization history | Persist and display past synchronization run logs (`BR-SYNC-10`) in reverse chronological order on `SCR-07`. |
| **FR-08-12** | Must Have | Preserve existing data when synchronization fails | Wrap catalog updates in transactional boundaries and validate feed completeness before commit so failed or incomplete runs never destroy or corrupt existing products, prices, or availability (`BR-SYNC-05`, `BR-SYNC-12`, Scenario E). |

---

## 3. Acceptance Scenarios (Given / When / Then)

### AC-A: Milk Carton Discovery
- **Given** a synced product catalog containing individual milk pouches/boxes, 4-packs (`Lốc 4`/`Lô 4`), and cartons (`Thùng 12 lốc 4 Sữa Dalatmilk không đường 180ml`, `Thùng 12 lô 4 sữa Vinamilk Green Farm 100% không đường 180ml`, `Thùng 48 sữa NutiMilk không đường 180ml`, `Thùng 48 sữa bịch TH true Milk ít đường 220ml`).
- **When** the user selects internal category `Sữa tươi` (`CAT-03 -> Sữa tươi`) and filters by `Loại đóng gói = Thùng (carton)`.
- **Then** only products confidently classified as fresh milk cartons are returned, **including** carton products whose source titles omit the word `"tươi"`, and excluding individual units, 4-packs, non-dairy items (`sữa tắm`, `thùng đa năng`), and items with `unknown` packaging.

### AC-B: Manual Price Override
- **Given** product `Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml` (`g:id=892001`) has a source reference price of `407,000 VND`.
- **When** the user enters a manual branch price of `415,000 VND` for intended branch **GO! Nha Trang** (`site_code=130`).
- **Then** the stored source reference price remains `407,000 VND`, the active resolved price when **GO! Nha Trang** is selected is `415,000 VND` labeled *"Giá tự nhập – GO! Nha Trang"*, and switching to another branch without a manual override resolves to the reference price `407,000 VND`.

### AC-C: Shopping List Price Snapshot
- **Given** a `DRAFT` shopping list contains `Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml` with a captured estimated price snapshot of `407,000 VND`.
- **When** a subsequent manual synchronization observes a new reference price of `410,000 VND` for that product.
- **Then** the catalog updates its reference price to `410,000 VND`, while the shopping list item retains its snapshot of `407,000 VND` unchanged until the user explicitly triggers *"Cập nhật giá mới nhất"* (Refresh Prices) or manually edits the item price.

### AC-D: Price History Recording Without Duplicates
- **Given** a product has a previously observed source reference price of `407,000 VND`.
- **When** a successful synchronization observes a new reference price of `410,000 VND`.
- **Then** exactly one new price-change history record (`410,000 VND` with sync timestamp) is created.
- **And when** a subsequent successful synchronization observes the same reference price (`410,000 VND`).
- **Then** no duplicate price-change history record is created.

### AC-E: Failed or Incomplete Synchronization Preservation
- **Given** an existing valid catalog of 11,992 synced products with reference prices and availability.
- **When** a manual synchronization fails due to a network timeout, HTTP `403`/`429`/`500`, malformed XML, or an incomplete/truncated feed (e.g., `local-inventory.xml` fails or XML returns catastrophically few items).
- **Then** all 11,992 existing products, their prices, availability flags, manual overrides, and manual categories remain completely intact, omitted items are **not** marked out of stock, and the failure is recorded in the synchronization history with a clear error message.

### AC-F: Shopping Cost Calculation & Checklist Behavior
- **Given** a shopping list for **GO! Nha Trang** contains 2 priced items: `1 × 407,000 VND` and `2 × 34,300 VND` (total estimated cost `475,600 VND`).
- **When** the user updates the second item's quantity from `2` to `3`.
- **Then** the estimated total immediately recalculates to `509,900 VND`.
- **And when** the user marks the first item (`407,000 VND`) as collected (`Đã mua`).
- **Then** the total estimated cost remains `509,900 VND` (not reduced to `102,900 VND`).

### AC-G: Unknown Price Handling in Shopping Lists
- **Given** a shopping list contains a priced catalog item (`1 × 407,000 VND`) and a manually entered item (`Rau cải xanh`, quantity `1`) with no estimated price (`null`).
- **When** the user views the shopping list total estimated cost.
- **Then** the system displays `407,000 VND` alongside a prominent warning badge indicating an incomplete estimate (e.g., *"Ước tính chưa đầy đủ – còn 1 sản phẩm chưa có giá"*), and never presents `407,000 VND` as a complete total or treats the unknown price as a confirmed `0 VND`.

### AC-H: Manual Category Correction Preservation
- **Given** a product originally auto-classified into `Chưa phân loại` (or another category) has been manually recategorized by the user to `Sữa & Chế phẩm sữa -> Sữa tươi`.
- **When** a subsequent manual synchronization runs and re-processes that product.
- **Then** the product's internal category remains `Sữa tươi` (manual classification preserved), while its separate `source_category` field reflects the latest synced provider value.

### AC-I: Unit Price Sorting Across Comparable Package Sizes
- **Given** the `Sữa tươi` category contains `Thùng 48 sữa bịch TH true Milk nguyên chất 220ml` (`446,000 VND`, `42,235 VND/L`), `Thùng 12 lốc 4 Sữa Dalatmilk không đường 180ml` (`407,000 VND`, `47,106 VND/L`), `Lốc 4 Sữa Dalatmilk không đường 180ml` (`34,300 VND`, `47,639 VND/L`), and an item measured in grams (`Sữa chua Dalatmilk 500g`).
- **When** the user sorts by `Giá / lít (Thấp -> Cao)`.
- **Then** the volume-based milk products sort in exact ascending VND/L order (`42,235` -> `47,106` -> `47,639`), and the gram-based product is not interleaved as a bogus VND/L entry.

### AC-J: Source Deduplication & Synthetic Quantity Exclusion
- **Given** GO!'s `/shopping-feed.xml` contains 12,987 rows with 995 duplicate `g:id` records (e.g., `g:id=259125` appearing twice) and `/feeds/local-inventory.xml` reports `g:availability="in_stock"` with random `g:quantity` values in `[18..68]`.
- **When** manual synchronization completes successfully.
- **Then** exactly 11,992 unique products are persisted without duplicate catalog entries, boolean availability (`in_stock` / `out_of_stock`) is stored, and the synthetic `g:quantity` numbers are never displayed as real store stock counts.
