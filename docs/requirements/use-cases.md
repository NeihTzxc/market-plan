# Use Cases Specification – MarketPlan V1.0

**Document Version:** 1.1 (Approved Requirements Baseline)  
**Phase:** Phase 03 – Business Requirements & Functional Specification  
**Primary Actor:** **Personal User**  
**External Data Provider:** **GO! Vietnam (`sieuthi-go.vn`)** *(not an application user)*  
**Total Use Cases:** 18 (`UC-01` – `UC-18`)  
**Status:** **Approved by Product Owner** (`OQ-01`–`OQ-13` applied).

---

## 1. End-to-End Business Workflow

```mermaid
flowchart LR
    UC01["UC-01: Sync GO! Data"] --> UC02["UC-02: Browse Categories"]
    UC01 --> UC03["UC-03: Search Products"]
    UC02 --> UC04["UC-04: Filter Packaging"]
    UC03 --> UC04
    UC04 --> UC05["UC-05: View Details"]
    UC04 --> UC06["UC-06: Compare Unit Prices"]
    UC05 --> UC07["UC-07: Manual Branch Price"]
    UC05 --> UC08["UC-08: View Price History"]
    UC05 --> UC09["UC-09: Fix Category"]
    UC05 --> UC11["UC-11: Add to List"]
    UC10["UC-10: Create List"] --> UC11
    UC11 --> UC12["UC-12: Update Quantities"]
    UC11 --> UC18["UC-18: Add Manual Item"]
    UC12 --> UC13["UC-13: Review Est. Cost"]
    UC13 --> UC14["UC-14: Refresh Prices"]
    UC13 --> UC15["UC-15: Use Checklist"]
    UC15 --> UC16["UC-16: Complete List"]
    UC16 --> UC17["UC-17: Duplicate List"]
```

---

## 2. Detailed Use Case Specifications

### UC-01: Synchronize Supermarket Data
- **Actor:** Personal User (External Provider: GO! Vietnam)
- **Description:** User manually triggers synchronization of GO! Vietnam branches, product catalog, reference prices, and reference availability.
- **Preconditions:** Application is running; no other sync run is currently in progress; internet connectivity is available.
- **Trigger:** User clicks *"Đồng bộ dữ liệu"* on Dashboard (`SCR-01`) or Data Synchronization (`SCR-07`).
- **Main Success Flow:**
  1. System acquires single-flight sync lock (`BR-SYNC-03`) and creates a `RUNNING` sync log record.
  2. System fetches GO! branches (`/api/store-get-list-store`), shopping feed (`/shopping-feed.xml`), and local inventory feed (`/feeds/local-inventory.xml`) with conservative spacing (`BR-SYNC-11`).
  3. System validates response status codes, XML structure, and anomaly thresholds (`BR-SYNC-12`, `OQ-04`: 80% count drop is an anomaly warning only, never destructive).
  4. System deduplicates identical source items by `g:id`, merges compatible non-conflicting fields, resolves conflicts in a **row-order-independent** manner (preserving previously valid prices or setting `Unknown` for new conflicting items, logging conflicts per `BR-SYNC-13`, `OQ-03`), runs deterministic packaging & category normalization (updating `auto_category_id` only, preserving `manual_category_id` per `BR-SYNC-07`), and discards synthetic `g:quantity`.
  5. Inside a transaction, system upserts branches, products, `last_seen_at`, reference prices (`price_observed_at`, `price_changed_at`), reference availability, and appends price-history records only for valid changed reference prices (`BR-PRICE-06`). Manual branch prices (`BR-SYNC-08`) and shopping list snapshots (`BR-SYNC-09`) remain untouched. Missing products are never hard-deleted or inferred `out_of_stock` (`BR-SYNC-06`).
  6. System marks the sync run `SUCCESS` (or `SUCCESS_WITH_WARNINGS` if anomaly/conflicts occurred), runs eligible 12-month price-history retention cleanup (`BR-PRICE-11`, `OQ-06`), and displays results to the user.
- **Alternative Flows:**
  - *A1 (No Price Changes):* All observed prices match existing records; sync succeeds with `price_changes = 0` and no duplicate history entries.
- **Exception Flows:**
  - *E1 (Concurrent Sync):* Another sync is already `RUNNING`; system rejects request (`409`) and displays active sync progress.
  - *E2 (Network / HTTP 401/403/429 / Parse / Incomplete Feed Error):* System aborts immediately, rolls back catalog changes, preserves all existing data (`BR-SYNC-05`), marks run `FAILED` (or `PARTIAL`), and displays error diagnostics.
- **Postconditions:** Catalog, branches, reference prices, and sync history reflect the validated feed, or remain unchanged on failure.
- **Related Business Rules:** `BR-SYNC-01`..`BR-SYNC-12`, `BR-PRICE-04`, `BR-PRICE-05`, `BR-PRICE-06`, `BR-CAT-02`, `BR-CAT-03`
- **Related Functional Requirements:** `FR-01-02`, `FR-01-03`, `FR-01-07`, `FR-08-01`..`FR-08-12`
- **Acceptance Criteria:** `AC-D`, `AC-E`, `AC-H`, `AC-J`

---

### UC-02: Browse Product Categories
- **Actor:** Personal User
- **Description:** User navigates the independent Vietnamese grocery taxonomy to discover products by category and subcategory.
- **Preconditions:** At least one successful synchronization has populated the catalog (or empty state is shown).
- **Trigger:** User selects a category from Dashboard (`SCR-01`) or Product Catalog (`SCR-02`).
- **Main Success Flow:**
  1. System displays Level 1 internal categories (`CAT-01`..`CAT-13` plus `CAT-00 Chưa phân loại`) with product counts.
  2. User selects a Level 1 category (e.g., `Sữa & Chế phẩm sữa`).
  3. System displays Level 2 subcategories (e.g., `Sữa tươi`, `Sữa chua ăn & uống`) and paginated products across that category.
  4. User selects a Level 2 subcategory (`Sữa tươi`); system filters products to `Sữa tươi` and exposes dairy-specific attribute facets (`Độ ngọt`, `Hương vị`).
- **Alternative Flows:**
  - *A1 (Uncategorized):* User selects `Chưa phân loại` to review products requiring manual classification.
- **Exception Flows:**
  - *E1 (Empty Catalog / Category):* System displays a clear Vietnamese empty state with link to run synchronization or clear filters.
- **Postconditions:** Filtered category product list is displayed.
- **Related Business Rules:** `BR-CAT-01`, `BR-CAT-04`
- **Related Functional Requirements:** `FR-01-06`, `FR-03-01`, `FR-04-01`, `FR-04-05`, `FR-05-05`, `FR-05-13`, `FR-05-14`
- **Acceptance Criteria:** `AC-A`

---

### UC-03: Search for Products
- **Actor:** Personal User
- **Description:** User searches the synced catalog by Vietnamese product name (accented or unaccented), multiple keywords, or EAN-13 barcode.
- **Preconditions:** Product catalog is synced.
- **Trigger:** User submits a search query in the search input on `SCR-02` (or header search bar).
- **Main Success Flow:**
  1. User enters a query (e.g., `"sua tuoi khong duong 180ml"`, `"thùng sữa Vinamilk"`, or barcode `"8938503131923"`).
  2. If input matches barcode format (numeric 8–14 digits), system prioritizes exact barcode lookup (`FR-05-04`).
  3. Otherwise, system normalizes Vietnamese diacritics, spacing typos, and synonyms (`BR-SEARCH-03`) and executes SQLite FTS5 multi-token search combined with any active structured filters.
  4. System renders paginated matching products with active resolved prices and provenance badges.
- **Alternative Flows:**
  - *A1 (Empty Query):* Clearing the search bar displays the full or currently filtered catalog.
- **Exception Flows:**
  - *E1 (No Matches):* System renders *"Không tìm thấy sản phẩm phù hợp"* with active filter chips and a *"Xóa bộ lọc"* action.
  - *E2 (Backend Error):* System displays a non-destructive retry banner.
- **Postconditions:** Relevant matching products are displayed.
- **Related Business Rules:** `BR-SEARCH-03`, `BR-PRICE-10`
- **Related Functional Requirements:** `FR-03-01`, `FR-05-01`..`FR-05-04`, `FR-05-13`
- **Acceptance Criteria:** `AC-A`

---

### UC-04: Filter Products by Packaging Attributes
- **Actor:** Personal User
- **Description:** User narrows catalog/search results by packaging type (e.g., Carton vs. 4-Pack), volume/weight, brand, price range, reference availability, and category-specific attributes.
- **Preconditions:** User is on Product Catalog (`SCR-02`).
- **Trigger:** User selects one or more filter facets (e.g., `Sữa tươi` + `Loại đóng gói = Thùng` + `Dung tích = 180ml` + `Độ ngọt = Không đường`).
- **Main Success Flow:**
  1. User applies filters in the desktop sidebar or mobile filter drawer.
  2. System combines facets with logical `AND` across groups and `OR` within multi-select groups, excluding products whose filtered attribute is `unknown` (`BR-SEARCH-01`).
  3. System updates paginated results and active filter summary chips.
- **Alternative Flows:**
  - *A1 (Clear Filters):* User clears individual chips or resets all filters to broaden results.
- **Exception Flows:**
  - *E1 (Invalid Price Range):* If `min_price > max_price`, inline validation highlights the field before querying.
  - *E2 (Zero Results):* Empty state suggests relaxing specific filters.
- **Postconditions:** Only reliably matching products (e.g., verified fresh milk cartons) are shown.
- **Related Business Rules:** `BR-SEARCH-01`, `BR-CAT-01`, `BR-PROV-01`
- **Related Functional Requirements:** `FR-05-05`..`FR-05-10`, `FR-05-13`, `FR-05-14`
- **Acceptance Criteria:** `AC-A`

---

### UC-05: View Product Details
- **Actor:** Personal User
- **Description:** User inspects complete product information, packaging breakdown, normalized unit prices, price provenance, manual branch override controls, price history, and official GO! link.
- **Preconditions:** Product exists in local database.
- **Trigger:** User selects a product card from `SCR-02` or a shopping list item on `SCR-06`.
- **Main Success Flow:**
  1. System loads product details (`SCR-03`) for the currently selected intended branch.
  2. System displays original title, image (or fallback), brand, barcode, internal category + preserved GO! source category, description, and official GO! URL link.
  3. System displays normalized packaging (`package_type`, `package_quantity`, unit/total volume or weight) or *"Chưa xác định"* where ambiguous.
  4. System resolves and displays active price (`BR-PRICE-10`), latest reference price + observation timestamp, normalized unit prices (`BR-PRICE-09`), and price history.
- **Alternative Flows:**
  - *A1 (Missing From Latest Feed):* If the product was absent from the latest complete sync, system displays an informational notice (*"Không còn xuất hiện trong nguồn đồng bộ gần nhất"*).
- **Exception Flows:**
  - *E1 (Product Not Found):* System renders a clean 404 state with link back to Product Catalog.
- **Postconditions:** User has full visibility into product specs, pricing provenance, and actions.
- **Related Business Rules:** `BR-PRICE-07`, `BR-PRICE-09`, `BR-PRICE-10`, `BR-CAT-02`, `BR-PROV-01`, `BR-PROV-02`
- **Related Functional Requirements:** `FR-02-04`, `FR-02-05`, `FR-03-02`..`FR-03-11`, `FR-04-07`, `FR-06-01`, `FR-06-02`, `FR-06-06`..`FR-06-10`
- **Acceptance Criteria:** `AC-B`, `AC-D`

---

### UC-06: Compare Normalized Product Prices
- **Actor:** Personal User
- **Description:** User sorts filtered products by selling price or normalized unit price (`Giá / lít`, `Giá / kg`, `Giá / đơn vị`) to identify the best value across different package sizes (e.g., 4-pack vs. 48-box carton vs. 48-pouch carton).
- **Preconditions:** User has a list of products on `SCR-02`.
- **Trigger:** User selects a sort option (`Giá bán thấp -> cao`, `Giá / lít thấp -> cao`, `Giá / kg thấp -> cao`, `Giá / đơn vị thấp -> cao`).
- **Main Success Flow:**
  1. System orders matching products using active resolved prices for the selected intended branch.
  2. When sorting by `Giá / lít`, only products with reliable `total_volume_ml > 0` are ranked by VND/L; non-volume or ambiguous products are placed at the end (or hidden with a clear notice per `BR-SEARCH-02`).
  3. System displays selling price alongside normalized unit price on each card for side-by-side comparison.
- **Alternative Flows:**
  - *A1 (Sort by Price / kg):* Ranks only products with reliable `total_weight_g > 0`.
- **Exception Flows:**
  - *E1 (No Comparable Products):* If no matching items have the selected measurement unit, system displays an explanatory note instead of fabricating unit prices (`BR-PRICE-09`).
- **Postconditions:** Products are accurately ranked for value comparison.
- **Related Business Rules:** `BR-PRICE-08`, `BR-PRICE-09`, `BR-PRICE-10`, `BR-SEARCH-02`
- **Related Functional Requirements:** `FR-03-09`, `FR-05-11`, `FR-05-12`, `FR-06-07`..`FR-06-09`
- **Acceptance Criteria:** `AC-I`

---

### UC-07: Enter a Manual Branch-Specific Price
- **Actor:** Personal User
- **Description:** User records, updates, or removes a manual branch-specific selling price override (e.g., shelf price observed at GO! Nha Trang) without modifying the source reference price.
- **Preconditions:** Product exists; an intended supermarket branch is selected.
- **Trigger:** User opens the *"Nhập giá tại chi nhánh"* control on Product Details (`SCR-03`).
- **Main Success Flow:**
  1. System shows the target branch name (e.g., **GO! Nha Trang**), current reference price (`407,000 VND`), and an integer VND input + optional note.
  2. User enters `415000` and saves.
  3. System validates integer `>= 0` (`BR-PRICE-01`), persists the override scoped to `(product, branch)` (`BR-PRICE-03`), and preserves the source reference price unchanged (`BR-PRICE-02`).
  4. System immediately updates active resolved price to `415,000 VND`, badge to *"Giá tự nhập – GO! Nha Trang"*, and recalculates normalized unit prices (`BR-PRICE-09`).
- **Alternative Flows:**
  - *A1 (Remove Manual Override):* User clicks *"Xóa giá tự nhập"*; system deletes the override for that branch and immediately reverts active price resolution to the latest source reference price (`FR-06-04`).
- **Exception Flows:**
  - *E1 (Invalid Input):* Negative, non-numeric, or decimal VND input is rejected with inline Vietnamese validation error.
- **Postconditions:** Branch override is saved (or removed) and survives future synchronizations (`BR-PRICE-04`).
- **Related Business Rules:** `BR-PRICE-01`..`BR-PRICE-04`, `BR-PRICE-09`, `BR-PRICE-10`, `BR-SYNC-08`
- **Related Functional Requirements:** `FR-02-03`, `FR-02-05`, `FR-06-03`, `FR-06-04`, `FR-06-10`
- **Acceptance Criteria:** `AC-B`

---

### UC-08: View Price History
- **Actor:** Personal User
- **Description:** User reviews how a product's observed source reference price has changed across past successful synchronization runs.
- **Preconditions:** Product exists in the catalog.
- **Trigger:** User views the *"Lịch sử giá tham khảo"* section on Product Details (`SCR-03`).
- **Main Success Flow:**
  1. System retrieves recorded reference price change entries for the product in reverse chronological order.
  2. System displays each observation date, observed reference price (VND), and increase/decrease delta relative to the prior entry.
- **Alternative Flows:**
  - *A1 (Single Observation):* Only one price point exists since initial sync; system displays that baseline price and notes *"Chưa ghi nhận biến động giá"*.
- **Exception Flows:**
  - *E1 (No History):* Displays empty-history state cleanly.
- **Postconditions:** User understands observed reference price trends.
- **Related Business Rules:** `BR-PRICE-05`, `BR-PRICE-06`, `BR-PRICE-07`
- **Related Functional Requirements:** `FR-06-02`, `FR-06-05`, `FR-06-06`
- **Acceptance Criteria:** `AC-D`

---

### UC-09: Correct Product Classification
- **Actor:** Personal User
- **Description:** User manually reassigns a product's internal category (e.g., moving an uncategorized or misclassified milk item into `Sữa tươi`) so it appears accurately in category discovery and persists across future syncs.
- **Preconditions:** Product exists in the catalog.
- **Trigger:** User clicks *"Đổi danh mục"* on Product Details (`SCR-03`) or Category Management (`SCR-04`).
- **Main Success Flow:**
  1. System displays the current internal category, classification source (`Tự động` vs `Thủ công`), preserved original GO! category, and the internal category tree selector.
  2. User selects the desired internal category (e.g., `Sữa & Chế phẩm sữa -> Sữa tươi`) and saves.
  3. System sets `manual_category_id` (`BR-CAT-03`, `OQ-02`), leaving `auto_category_id` and the original GO! source category untouched (`BR-CAT-02`).
- **Alternative Flows:**
  - *A1 (Reset to Automatic):* User clicks *"Đặt lại phân loại tự động"*; system clears `manual_category_id` so effective category immediately reverts to `auto_category_id` (`OQ-02`).
- **Exception Flows:**
  - *E1 (Invalid/Inactive Category):* System rejects assignment to a non-existent category.
- **Postconditions:** Product appears under the corrected internal category and survives subsequent synchronizations (`BR-SYNC-07`).
- **Related Business Rules:** `BR-CAT-01`..`BR-CAT-04`, `BR-SYNC-07`
- **Related Functional Requirements:** `FR-04-04`, `FR-04-05`, `FR-04-07`
- **Acceptance Criteria:** `AC-H`

---

### UC-10: Create a Shopping List
- **Actor:** Personal User
- **Description:** User creates a new shopping list with a custom name and intended supermarket branch for an upcoming trip.
- **Preconditions:** At least one supermarket branch exists (or GO! branches have been synced).
- **Trigger:** User clicks *"Tạo danh sách mới"* on Dashboard (`SCR-01`) or Shopping Lists (`SCR-05`).
- **Main Success Flow:**
  1. User enters list name (e.g., *"Mua sắm tuần này"*) and selects intended branch (defaulting to preferred branch, e.g., **GO! Nha Trang**).
  2. System validates non-empty name and valid branch (`BR-SHOP-01`).
  3. System creates the list with status `DRAFT` and estimated total `0 VND`, then opens Shopping List Details (`SCR-06`).
- **Alternative Flows:**
  - *A1 (Inline Creation While Adding Product):* User creates a new list directly inside the "Add to List" modal from `SCR-02` or `SCR-03`.
- **Exception Flows:**
  - *E1 (Blank Name):* Validation error prompts the user to enter a list name.
- **Postconditions:** A new `DRAFT` shopping list bound to one intended branch is persisted.
- **Related Business Rules:** `BR-SHOP-01`, `BR-SHOP-10`
- **Related Functional Requirements:** `FR-07-01`, `FR-07-02`, `FR-07-03`
- **Acceptance Criteria:** `AC-F`

---

### UC-11: Add Products to a Shopping List
- **Actor:** Personal User
- **Description:** User adds a catalog product to an active (`DRAFT` or `SHOPPING`) shopping list with a selling-unit quantity and captures its estimated price snapshot.
- **Preconditions:** Product exists; an active shopping list exists (or is created inline).
- **Trigger:** User clicks *"Thêm vào danh sách"* on `SCR-02`, `SCR-03`, or searches/adds from within `SCR-06`.
- **Main Success Flow:**
  1. User selects target shopping list and enters selling-unit quantity (default `1`, `BR-SHOP-02`, `BR-SHOP-03`).
  2. System resolves the product's active price for the list's intended branch (`BR-PRICE-10`).
  3. System saves the item with its captured `estimated_unit_price` snapshot and provenance (`BR-SHOP-05`) and recalculates the list's estimated total (`BR-SHOP-04`).
- **Alternative Flows:**
  - *A1 (Product Already in List):* System increments the existing catalog item's quantity, preserves any manually edited item price, and notifies the user (`OQ-08`, `BR-SHOP-13`).
  - *A2 (Product Has Unknown Price):* Item is added with `estimated_unit_price = null`, triggering the incomplete-total warning (`BR-SHOP-11`).
- **Exception Flows:**
  - *E1 (Target List Completed):* Completed lists cannot be selected as add targets (`BR-SHOP-09`).
  - *E2 (Non-Positive Quantity):* Validation rejects `<= 0`.
- **Postconditions:** Catalog item with price snapshot is added to the list.
- **Related Business Rules:** `BR-SHOP-02`..`BR-SHOP-06`, `BR-SHOP-11`, `BR-PRICE-10`
- **Related Functional Requirements:** `FR-03-11`, `FR-07-04`, `FR-07-08`
- **Acceptance Criteria:** `AC-C`, `AC-F`, `AC-G`

---

### UC-12: Update Shopping List Quantities
- **Actor:** Personal User
- **Description:** User increases, decreases, edits, or removes items in an active shopping list, or adjusts an individual item's estimated price.
- **Preconditions:** Shopping list is in `DRAFT` or `SHOPPING` status and contains items.
- **Trigger:** User taps `+/-`, edits quantity, edits line item price, or clicks delete on `SCR-06`.
- **Main Success Flow:**
  1. User modifies an item's quantity (`> 0`) or estimated unit price (`>= 0` integer VND).
  2. System validates input (`BR-SHOP-02`, `BR-PRICE-01`), saves the change, and immediately recalculates line subtotal and total estimated cost (`BR-SHOP-04`).
- **Alternative Flows:**
  - *A1 (Remove Item):* User deletes an item; system removes it and recalculates the total.
- **Exception Flows:**
  - *E1 (Invalid Quantity/Price):* Rejects `<= 0` quantity or invalid price with inline feedback.
  - *E2 (List Completed):* Controls are disabled/read-only (`BR-SHOP-09`).
- **Postconditions:** Updated quantities/prices and accurate estimated total are persisted.
- **Related Business Rules:** `BR-SHOP-02`..`BR-SHOP-04`, `BR-SHOP-09`, `BR-PRICE-01`
- **Related Functional Requirements:** `FR-07-05`, `FR-07-06`, `FR-07-07`, `FR-07-08`
- **Acceptance Criteria:** `AC-F`

---

### UC-13: Review Estimated Shopping Cost
- **Actor:** Personal User
- **Description:** User reviews the total estimated cost of a shopping list (and per-item subtotals) before visiting the supermarket, including clear notice when any item lacks a price.
- **Preconditions:** Shopping list exists.
- **Trigger:** User views Dashboard (`SCR-01`), Shopping Lists (`SCR-05`), or Shopping List Details (`SCR-06`).
- **Main Success Flow:**
  1. System sums `quantity × estimated_unit_price` over all priced items (`BR-SHOP-04`).
  2. System displays the total in integer VND (e.g., `509.900 ₫`) alongside item count and price provenance cues.
  3. If any items have unknown prices (`null`), system prominently displays *"Ước tính chưa đầy đủ – còn N sản phẩm chưa có giá"* (`BR-SHOP-11`).
- **Alternative Flows:**
  - *A1 (All Items Priced):* Total is displayed cleanly with no incomplete warning.
- **Exception Flows:**
  - *E1 (Empty List):* Displays `0 ₫` and empty-list prompt.
- **Postconditions:** User has an honest pre-trip cost estimate with zero hidden budget alerts (`BD-06`).
- **Related Business Rules:** `BR-SHOP-04`, `BR-SHOP-08`, `BR-SHOP-10`, `BR-SHOP-11`, `BR-PRICE-01`
- **Related Functional Requirements:** `FR-01-05`, `FR-07-08`
- **Acceptance Criteria:** `AC-F`, `AC-G`

---

### UC-14: Refresh Shopping List Prices
- **Actor:** Personal User
- **Description:** User explicitly compares shopping list item price snapshots against the latest resolved catalog/branch prices and confirms updates for changed items.
- **Preconditions:** Shopping list is `DRAFT` or `SHOPPING` and contains catalog items.
- **Trigger:** User clicks *"Cập nhật giá mới nhất"* on `SCR-06`.
- **Main Success Flow:**
  1. System evaluates current resolved active prices (`BR-PRICE-10`) for each catalog item against the list's intended branch.
  2. System displays a preview dialog listing only items whose price changed (product name, old snapshot price, new resolved price, delta, and provenance), leaving manually entered non-catalog items untouched.
  3. User confirms the refresh; manually edited line prices are **skipped by default** unless the user explicitly opts them in (`OQ-10`).
  4. System updates the confirmed item price snapshots and recalculates the total estimated cost (`BR-SHOP-07`).
- **Alternative Flows:**
  - *A1 (No Changes Detected):* System notifies *"Tất cả giá trong danh sách đã là mới nhất"*.
  - *A2 (User Cancels):* Existing price snapshots remain untouched.
- **Exception Flows:**
  - *E1 (Completed List):* Action is unavailable on `COMPLETED` lists (`BR-SHOP-09`).
- **Postconditions:** Selected item price snapshots reflect latest resolved prices with transparent diff review.
- **Related Business Rules:** `BR-SHOP-06`, `BR-SHOP-07`, `BR-SHOP-09`, `BR-PRICE-10`
- **Related Functional Requirements:** `FR-07-14`
- **Acceptance Criteria:** `AC-C`

---

### UC-15: Use a Shopping Checklist
- **Actor:** Personal User
- **Description:** While physically inside the supermarket, the user checks off items placed into their physical shopping cart on a mobile-friendly checklist.
- **Preconditions:** Shopping list exists in `DRAFT` or `SHOPPING` status with at least one item.
- **Trigger:** User taps an item checkbox on `SCR-06` (or clicks *"Bắt đầu đi siêu thị"*).
- **Main Success Flow:**
  1. If the list is in `DRAFT`, checking the first item (or clicking start) transitions status to `SHOPPING`.
  2. System toggles the item's `is_collected` flag and visually marks it collected (e.g., strikethrough / moved to collected group while keeping full visibility).
  3. System updates checklist progress (`3 / 10 sản phẩm đã chọn`) while keeping the list's total estimated cost **unchanged** (`BR-SHOP-08`).
- **Alternative Flows:**
  - *A1 (Uncheck Item):* User unchecks an item if put back on the shelf; progress updates immediately.
- **Exception Flows:**
  - *E1 (Network Loss in Store):* V1.0 requires online backend access (`OQ-11`); display clear retry feedback. Offline checklist persistence and sync are deferred to V1.1 (`NFR-07`).
- **Postconditions:** Checklist progress reflects physical cart state without altering total estimated cost.
- **Related Business Rules:** `BR-SHOP-08`, `BR-SHOP-09`
- **Related Functional Requirements:** `FR-07-09`
- **Acceptance Criteria:** `AC-F`

---

### UC-16: Complete a Shopping List
- **Actor:** Personal User
- **Description:** User marks a shopping trip complete, freezing the list as a read-only historical record.
- **Preconditions:** Shopping list is in `DRAFT` or `SHOPPING` status.
- **Trigger:** User clicks *"Hoàn thành mua sắm"* on `SCR-06`.
- **Main Success Flow:**
  1. If unchecked items remain, system warns the user showing collected vs. unchecked counts and requires explicit confirmation (`OQ-09`, `BR-SHOP-14`).
  2. User confirms completion.
  3. System transitions list status to `COMPLETED`, records `completed_at`, and freezes all items, quantities, price snapshots, and total estimated cost (`BR-SHOP-09`).
- **Alternative Flows:**
  - *A1 (User Cancels):* List stays active (`SHOPPING` or `DRAFT`).
- **Exception Flows:**
  - *E1 (Empty List):* Prevent completing an empty list (or confirm archival) with clear guidance.
- **Postconditions:** Completed list moves to historical view (`FR-07-11`) and cannot be modified.
- **Related Business Rules:** `BR-SHOP-09`, `BR-SHOP-10`
- **Related Functional Requirements:** `FR-07-10`, `FR-07-11`
- **Acceptance Criteria:** `AC-F`

---

### UC-17: Duplicate a Previous Shopping List
- **Actor:** Personal User
- **Description:** User creates a new `DRAFT` shopping list by copying items and quantities from a previous or completed shopping list to speed up recurring trips.
- **Preconditions:** At least one existing shopping list (`DRAFT`, `SHOPPING`, or `COMPLETED`) exists.
- **Trigger:** User clicks *"Nhân bản danh sách"* on `SCR-05` or `SCR-06`.
- **Main Success Flow:**
  1. System creates a new `DRAFT` list with default copy name (e.g., *"[Tên gốc] (Bản sao)"*) and the same intended branch.
  2. System copies all catalog and manual items with their original quantities, resetting all `is_collected` flags to `false`.
  3. For catalog items, system captures **fresh** resolved active prices for the intended branch (`BR-PRICE-10`, `BR-SHOP-05`); for manual items, copies prior name/unit/estimated price (or `null`).
  4. System opens the new `DRAFT` list on `SCR-06`.
- **Alternative Flows:**
  - *A1 (Catalog Item Missing from Latest Feed):* Item is still copied with an informational badge and its last known price (or `null` if none).
- **Exception Flows:**
  - *E1 (Source List Deleted):* Displays clean error message.
- **Postconditions:** Original historical list remains untouched; new editable `DRAFT` list is ready.
- **Related Business Rules:** `BR-SHOP-01`, `BR-SHOP-05`, `BR-SHOP-09`, `BR-PRICE-10`
- **Related Functional Requirements:** `FR-07-11`, `FR-07-12`
- **Acceptance Criteria:** `AC-C`, `AC-G`

---

### UC-18: Add a Manually Entered Shopping Item
- **Actor:** Personal User
- **Description:** User adds a free-text item that is not present in GO!'s catalog (e.g., fresh market herbs, custom bakery item, or loose-weight produce) to an active shopping list.
- **Preconditions:** Shopping list is `DRAFT` or `SHOPPING`.
- **Trigger:** User clicks *"Thêm mục tự nhập"* on `SCR-06`.
- **Main Success Flow:**
  1. User enters item name (required), quantity (`> 0`, `BR-SHOP-02`, `BR-SHOP-12`), optional unit label (e.g., `kg`, `bó`, `gói`), and optional estimated unit price in integer VND.
  2. System validates inputs and appends the manual item clearly badged as *"Tự nhập"*.
  3. If an estimated price was entered, system includes `quantity × estimated_unit_price` in the estimated total; if left blank (`null`), system displays *"Chưa có giá"* and flags the list total as incomplete (`BR-SHOP-11`).
- **Alternative Flows:**
  - *A1 (Add Price Later):* User later enters an estimated price on the manual item (`UC-12`); incomplete-total warning disappears if all items are now priced.
- **Exception Flows:**
  - *E1 (Blank Name or Non-Positive Quantity):* Inline Vietnamese validation error blocks submission.
- **Postconditions:** Manual item is stored on the list and excluded from automatic catalog price refresh (`UC-14`).
- **Related Business Rules:** `BR-SHOP-02`, `BR-SHOP-04`, `BR-SHOP-11`, `BR-SHOP-12`, `BR-PRICE-01`
- **Related Functional Requirements:** `FR-07-08`, `FR-07-13`
- **Acceptance Criteria:** `AC-G`
