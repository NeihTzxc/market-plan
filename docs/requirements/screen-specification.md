# Screen Specifications – MarketPlan V1.0

**Document Version:** 1.1 (Approved Requirements Baseline)  
**Phase:** Phase 03 – Business Requirements & Functional Specification  
**Status:** **Approved by Product Owner** (`OQ-01`–`OQ-13` applied; offline checklist explicitly deferred to V1.1 per `OQ-11`).  
**Design Principles:**
- **Consumer-oriented grocery shopping interface** (clean cards, readable VND prices, quick filters, mobile-first checklist ergonomics — explicitly **not** a dense enterprise admin dashboard).
- **Vietnamese user-facing UI labels** across all screens; English for technical docs and code (`NFR-14`).
- Built selectively with Vue 3 (`<script setup lang="ts">`) + Vuestic UI components (`NFR-06`).
- Every price badge visibly communicates provenance (`Giá tham khảo từ nguồn GO!` vs `Giá tự nhập – [Chi nhánh]`).

---

## Screen Navigation Map

| ID | Screen Name | Vietnamese Title | Route | Primary Purpose |
| --- | --- | --- | --- | --- |
| **SCR-01** | Dashboard | Trang chủ | `/` | High-level overview of synced catalog, active lists, quick categories, and manual sync |
| **SCR-02** | Product Catalog | Danh mục sản phẩm | `/products` | Category browsing, Vietnamese search, advanced packaging/attribute filters, and unit-price sorting |
| **SCR-03** | Product Details | Chi tiết sản phẩm | `/products/:id` | Complete specs, packaging breakdown, price provenance, manual branch override, price history, add to list |
| **SCR-04** | Category Management | Quản lý danh mục | `/categories` | Internal category tree administration, source category mapping overview, uncategorized review |
| **SCR-05** | Shopping Lists | Danh sách mua sắm | `/shopping-lists` | Manage active (`DRAFT`/`SHOPPING`) and historical (`COMPLETED`) lists, create & duplicate lists |
| **SCR-06** | Shopping List Details | Chi tiết danh sách mua sắm | `/shopping-lists/:id` | Pre-trip planning, quantity/price edits, manual items, explicit price refresh, in-store checklist |
| **SCR-07** | Data Synchronization | Đồng bộ dữ liệu | `/sync` | Manual GO! sync trigger, live progress, latest results, and synchronization run history |
| **SCR-08** | Settings | Cài đặt | `/settings` | Default intended branch selection, provider/provenance info, display preferences, data compliance notice |

---

## SCR-01: Dashboard (`/`)

- **Purpose:** Give the Personal User an immediate overview of catalog readiness, active shopping trips with estimated totals, quick entry into common grocery categories, and one-click manual sync.
- **Related Functional Requirements:** `FR-01-01`..`FR-01-07`, `FR-02-03`, `FR-02-05`, `FR-07-08`
- **Displayed Information:**
  - Selected intended branch banner (e.g., *"Chi nhánh dự kiến: GO! Nha Trang – Giá tham khảo từ nguồn công khai GO! có thể khác tại chi nhánh"*).
  - Compact summary strip: *Tổng sản phẩm* (`11.992`), *Đồng bộ gần nhất* (timestamp), *Trạng thái đồng bộ* (badge).
  - *Danh sách mua sắm đang hoạt động* (`DRAFT` & `SHOPPING` lists) showing list name, branch, item count, collected progress, and *Tổng ước tính* (with incomplete-total badge if any unpriced item exists; **no budget bar or overspending alert**).
  - *Khám phá nhanh theo ngành hàng* shortcut grid (e.g., `Sữa tươi`, `Thịt, Cá & Trứng`, `Rau củ & Trái cây`, `Đồ uống`, `Gia vị`, `Chăm sóc nhà cửa`).
- **User Actions:** Click *"Đồng bộ dữ liệu"* (`UC-01`), jump to quick category (`UC-02`), open an active shopping list (`SCR-06`), click *"Tạo danh sách mới"* (`UC-10`), switch intended branch shortcut (`SCR-08`).
- **Input Validation:** Disable *"Đồng bộ dữ liệu"* while a sync is `RUNNING` (`BR-SYNC-03`).
- **Loading State:** Skeleton cards for summary strip, active lists, and category shortcuts.
- **Empty State:** Before first sync: welcoming callout *"Chưa có dữ liệu sản phẩm GO!. Nhấn Đồng bộ dữ liệu để bắt đầu."* When no active lists exist: *"Chưa có danh sách mua sắm nào"* with *"Tạo danh sách mới"* CTA.
- **Error State:** Non-blocking top error alert with *"Thử lại"* button if dashboard API fails.
- **Desktop Behavior:** 2-column content layout (active shopping lists + quick categories) under compact top summary strip; persistent top/side navigation.
- **Mobile Behavior:** Single-column stacked layout with horizontal-scrollable quick category chips and sticky bottom navigation bar (*Trang chủ*, *Sản phẩm*, *Danh sách*, *Đồng bộ*).
- **Offline Behavior:** V1.0 requires online backend access (`OQ-11`); displays cached app shell with online-required banner (*"Đang ngoại tuyến – V1.0 yêu cầu kết nối mạng"*). Offline shopping list viewing and checklist functionality are deferred to V1.1 (`NFR-07`).
- **Acceptance Criteria:** Displays accurate product count, last sync timestamp/status, active lists with honest estimated totals (`AC-G`), quick category links, and working manual sync button without budget limits (`BD-06`).

---

## SCR-02: Product Catalog (`/products`)

- **Purpose:** Primary product discovery workspace supporting category navigation, accented/unaccented Vietnamese search, barcode lookup, packaging & category-specific filtering, and selling/unit-price sorting.
- **Related Functional Requirements:** `FR-02-05`, `FR-03-01`, `FR-03-03`..`FR-03-09`, `FR-03-11`, `FR-04-05`, `FR-05-01`..`FR-05-14`, `FR-06-01`, `FR-06-07`..`FR-06-10`
- **Displayed Information:**
  - Search bar (*"Tìm tên sản phẩm, thương hiệu hoặc mã vạch..."*) + active branch provenance pill.
  - Facet controls: *Danh mục* (L1/L2 + `Chưa phân loại`), *Thương hiệu*, *Loại đóng gói* (`Thùng`, `Lốc/Lô`, `Hộp`, `Bịch/Túi`, `Chai`, `Lon`), *Dung tích / Khối lượng*, *Khoảng giá (VND)*, *Tình trạng (tham khảo)*, and dynamic category attributes (e.g., *Độ ngọt* for `Sữa & Chế phẩm sữa`).
  - Sort dropdown: *Liên quan nhất*, *Giá bán: Thấp -> Cao*, *Giá bán: Cao -> Thấp*, *Giá / lít: Thấp -> Cao*, *Giá / kg: Thấp -> Cao*, *Giá / đơn vị: Thấp -> Cao*.
  - Result count, active filter chips, paginated product cards (image/placeholder, title, brand, packaging pill `Thùng 48 × 180ml`, active price + provenance badge, normalized unit price `47.106 ₫/lít`, reference availability badge, quick *"+ Thêm vào danh sách"* button).
- **User Actions:** Search text/barcode (`UC-03`), select category (`UC-02`), apply/clear filters (`UC-04`), change sort order (`UC-06`), paginate, open product details (`UC-05`), quick-add to shopping list (`UC-11`).
- **Input Validation:** Price range `min` and `max` must be non-negative integers with `min <= max`; volume/weight bounds must be `>= 0`.
- **Loading State:** Skeleton grid of product cards while keeping search bar and selected filters interactive.
- **Empty State:** *"Không tìm thấy sản phẩm phù hợp"* showing active filter chips and a one-click *"Xóa bộ lọc"* button. If catalog is empty: link to `SCR-07` to run initial sync.
- **Error State:** Inline error card with *"Tải lại"* action preserving query parameters in URL.
- **Desktop Behavior:** Left sticky filter sidebar (280px) + right 3–4 column responsive product card grid; URL query string syncs all filters/page for shareable/back-button navigation.
- **Mobile Behavior:** Sticky top search bar + horizontal sort/filter trigger row opening a bottom-sheet/drawer for facets; 1–2 column compact cards with large tap targets.
- **Offline Behavior:** Offline notice explaining catalog search requires backend connection.
- **Acceptance Criteria:** Satisfies `AC-A` (fresh milk cartons found via `Sữa tươi` + `Thùng` even without `"tươi"` in title) and `AC-I` (accurate unit-price sorting across comparable units).

---

## SCR-03: Product Details (`/products/:id`)

- **Purpose:** Provide full transparency on a single product's normalized attributes, pricing provenance, manual branch override management, observed reference price history, category override, and shopping list actions.
- **Related Functional Requirements:** `FR-02-04`, `FR-02-05`, `FR-03-02`..`FR-03-11`, `FR-04-04`, `FR-04-07`, `FR-06-01`..`FR-06-10`
- **Displayed Information:**
  - Header: Product title, product image (where permitted) or fallback icon, brand, EAN-13 barcode, official GO! link (*"Xem trên sieuthi-go.vn"*), and missing-from-latest-feed badge if applicable.
  - Pricing Panel:
    - Prominent **Active Price** for selected intended branch (`BR-PRICE-10`) with provenance badge (*"Giá tự nhập – GO! Nha Trang"* or *"Giá tham khảo từ nguồn công khai GO!"*).
    - Always-visible **Source Reference Price** (`Giá tham khảo`) + *Cập nhật lúc* (`price_observed_at`) and *Thay đổi gần nhất* (`price_changed_at`) timestamps (`FR-06-02`), with a **7-day stale reference price badge** (`OQ-12`), plus reference availability status (*"Còn hàng (tham khảo)"* — explicitly **not** showing synthetic `g:quantity`).
    - **Normalized Unit Prices:** *Giá / đơn vị*, *Giá / lít*, *Giá / kg* (displayed only when reliable per `BR-PRICE-09`).
    - **Manual Branch Price Form:** Input integer VND + optional note for selected branch (`FR-06-03`), displaying original observation timestamp with a **30-day stale manual price badge** (never auto-expired, `OQ-05`), plus *"Xóa giá tự nhập"* button if an override exists (`FR-06-04`).
  - Packaging & Specs Section: `Loại đóng gói`, `Số lượng`, `Dung tích / Khối lượng đơn vị`, `Tổng dung tích / khối lượng`, category-specific attributes (`Độ ngọt`, `Hương vị`), or *"Chưa xác định"* for unknown fields.
  - Classification Section: Effective internal category path + badge (`Phân loại tự động` vs `Phân loại thủ công`), *"Đổi danh mục"* button (`FR-04-04`), *"Đặt lại phân loại tự động"* (Reset to Auto) button when manually overridden (`OQ-02`), and preserved GO! source category (`FR-04-07`).
  - Price History Section (*"Lịch sử giá tham khảo (12 tháng gần nhất)"*): Reverse-chronological table/sparkline of observed reference price changes within the 12-month retention window (`FR-06-05`, `FR-06-06`, `OQ-06`).
  - Action Bar: Quantity stepper + *"Thêm vào danh sách mua sắm"* selector (`FR-03-11`).
- **User Actions:** Save/remove manual branch price (`UC-07`), change internal category (`UC-09`), inspect price history (`UC-08`), open official GO! page, add to shopping list (`UC-11`).
- **Input Validation:** Manual price must be a non-negative integer VND (`>= 0`, no decimals); note max length 200 chars; add-to-list quantity `> 0`.
- **Loading State:** Structured skeleton for image, price card, attributes, and price history table.
- **Empty State:** If price history has only 1 entry: *"Chưa ghi nhận biến động giá kể từ lần đồng bộ đầu tiên."*
- **Error State:** Product not found (`404`) displays *"Không tìm thấy sản phẩm"* with *"Quay lại danh mục"* button; inline validation/save errors preserve user input.
- **Desktop Behavior:** 2-column hero (image + pricing/actions) above tabbed or stacked specs, classification, and price history sections.
- **Mobile Behavior:** Single-column layout with sticky bottom *"Thêm vào danh sách"* action bar.
- **Offline Behavior:** Offline notice; mutations disabled while offline.
- **Acceptance Criteria:** Satisfies `AC-B` (manual branch price isolated from reference price), `AC-D` (accurate non-duplicate price history), and `AC-H` (manual category correction persisted).

---

## SCR-04: Category Management (`/categories`)

- **Purpose:** Manage the independent internal Vietnamese grocery taxonomy, inspect mappings from GO!'s 28 source categories, and quickly review/recategorize `Chưa phân loại` products.
- **Related Functional Requirements:** `FR-04-01`..`FR-04-07`
- **Displayed Information:**
  - Internal 2-level category tree (`CAT-01`..`CAT-13` + `CAT-00 Chưa phân loại`) with product counts per node.
  - Source category mapping overview table (GO! `google_product_category` / slug -> default internal category).
  - Dedicated *"Sản phẩm chưa phân loại"* quick-triage list with inline category dropdown for fast manual recategorization (`FR-04-04`, `FR-04-05`).
- **User Actions:** Create, rename, reorder, or deactivate custom internal categories (`FR-04-06`), inspect source-to-internal mapping (`FR-04-02`), reassign products (`UC-09`), jump to filtered catalog for any category.
- **Input Validation:** Category name required (unique within same parent); cannot delete system `Chưa phân loại` or categories with assigned products without selecting a replacement category.
- **Loading State:** Tree and table skeletons.
- **Empty State:** If `Chưa phân loại` has 0 items: *"Tất cả sản phẩm đã được phân loại."*
- **Error State:** Inline error toast/banner on save failure without losing unsaved edits.
- **Desktop Behavior:** Split view — category tree on left, selected category details / uncategorized triage table on right.
- **Mobile Behavior:** Expandable accordion for category tree + stacked cards for uncategorized triage.
- **Offline Behavior:** Read-only offline notice; management actions disabled.
- **Acceptance Criteria:** Internal categories remain decoupled from packaging attributes (`BR-CAT-01`), original GO! source categories stay intact (`BR-CAT-02`), and manual recategorizations persist across sync (`AC-H`).

---

## SCR-05: Shopping Lists (`/shopping-lists`)

- **Purpose:** Overview and management hub for active (`DRAFT`, `SHOPPING`) and historical (`COMPLETED`) shopping lists.
- **Related Functional Requirements:** `FR-07-01`..`FR-07-03`, `FR-07-08`, `FR-07-11`, `FR-07-12`
- **Displayed Information:**
  - Segmented tabs: *Đang hoạt động* (`DRAFT`, `SHOPPING`) and *Đã hoàn thành* (`COMPLETED`).
  - List cards displaying: list name, status badge (*Nháp*, *Đang mua*, *Đã hoàn thành*), intended branch (e.g., *GO! Nha Trang*), created/completed date, item progress (`3/10 đã chọn`), and *Tổng ước tính* (with incomplete-total badge if any item has unknown price).
- **User Actions:** Click *"Tạo danh sách mới"* modal (`UC-10`), open list details (`SCR-06`), rename or delete a `DRAFT` list, duplicate any list (`UC-17`).
- **Input Validation:** List name required (1–120 chars); intended branch required (`BR-SHOP-01`).
- **Loading State:** Card list skeletons.
- **Empty State:** *"Chưa có danh sách mua sắm nào"* with primary *"Tạo danh sách mới"* button.
- **Error State:** Error banner with *"Thử lại"* action.
- **Desktop Behavior:** Responsive 2–3 column card grid with top *"Tạo danh sách mới"* button.
- **Mobile Behavior:** Single-column stacked cards with floating/sticky *"Tạo danh sách mới"* action button.
- **Offline Behavior:** V1.0 requires online backend access (`OQ-11`) and displays an online-required notice; offline viewing/editing of shopping lists is deferred to V1.1 (`NFR-07`).
- **Acceptance Criteria:** Clearly separates active and completed lists, shows honest estimated totals (`AC-G`) without budget alerts (`BD-06`), and supports list creation and duplication.

---

## SCR-06: Shopping List Details (`/shopping-lists/:id`)

- **Purpose:** Dual-mode workspace for pre-trip shopping planning (`DRAFT`) and fast, thumb-friendly in-store checkout checklist (`SHOPPING`), plus read-only archival review (`COMPLETED`).
- **Related Functional Requirements:** `FR-02-03`, `FR-02-05`, `FR-07-02`..`FR-07-14`, `FR-06-10`
- **Displayed Information:**
  - Header: Editable list name (when not completed), status badge, intended branch selector/label (with reference-price disclaimer), *"Cập nhật giá mới nhất"* button (`FR-07-14`), *"Hoàn thành mua sắm"* button (`FR-07-10`), *"Nhân bản"* button (`FR-07-12`).
  - Sticky Cost Summary Bar: *Tổng ước tính* (integer VND, **never reduced when checking off items** per `BR-SHOP-08`), progress indicator (`3 / 10 đã chọn`), and prominent warning banner whenever any item has unknown price (*"Ước tính chưa đầy đủ – còn N sản phẩm chưa có giá"*, `BR-SHOP-11`).
  - Item Rows (grouped optionally by internal category or uncollected/collected): checkbox (`FR-07-09`), product name & packaging unit (e.g., `Thùng 12 lốc 4 × 180ml` or badge `Tự nhập`), quantity stepper (`FR-07-05`), editable estimated unit price + provenance badge (`FR-07-07`), line subtotal, delete button (`FR-07-06`), and link to `SCR-03` (for catalog items).
- **User Actions:** Add catalog product (`UC-11`), add manual non-catalog item (`UC-18`), update quantity/price or remove item (`UC-12`), explicitly refresh prices with diff preview modal (`UC-14`), toggle collected checkboxes (`UC-15`), complete list (`UC-16`), duplicate list (`UC-17`).
- **Input Validation:** Fixed-point quantity strictly `> 0` (`scale = 1000`, whole units for packaged products, up to 3 decimals for weight-based items; unsupported precision rejected per `OQ-07`, `BR-SHOP-02`, `BR-SHOP-12`); estimated price optional (`null`) or integer `>= 0` VND (`BR-PRICE-01`); manual item name required (1–150 chars). Completing a list with unchecked items triggers a warning confirmation (`OQ-09`). Price refresh skips manually edited prices by default (`OQ-10`).
- **Loading State:** Header + item list skeletons; optimistic or disabled-while-saving toggle state on checkboxes.
- **Empty State:** *"Danh sách đang trống"* with two CTAs: *"Tìm trong danh mục"* (`SCR-02`) and *"Thêm mục tự nhập"* (`UC-18`).
- **Error State:** 404 screen if list missing; inline toast + rollback if a quantity/checkbox save fails.
- **Desktop Behavior:** Wide readable table/card list with right sticky summary & quick-add panel.
- **Mobile Behavior:** **Checklist-optimized single-column layout**: large 44×44px checkboxes, compact +/- quantity buttons, sticky bottom bar showing *Tổng ước tính* and *Đã chọn X/Y*.
- **Offline Behavior:** V1.0 requires online backend access (`OQ-11`) and shows a clear offline banner; offline shopping list and checklist functionality are deferred to V1.1 (`NFR-07`).
- **Acceptance Criteria:** Satisfies `AC-C` (snapshots preserved across sync until explicit refresh), `AC-F` (quantity recalculates total; checking collected does NOT reduce total), and `AC-G` (incomplete total warning for unpriced items).

---

## SCR-07: Data Synchronization (`/sync`)

- **Purpose:** Dedicated control center for explicitly triggering GO! Vietnam data synchronization, monitoring live progress, reviewing feed quality/results, and inspecting historical sync runs.
- **Related Functional Requirements:** `FR-02-01`, `FR-02-04`, `FR-08-01`..`FR-08-12`
- **Displayed Information:**
  - Provider card: `GO! Vietnam (sieuthi-go.vn)`, permitted public source endpoints used, note confirming manual-only synchronization (`BD-04`) and reference-price scope (`BD-01`).
  - Action panel: *"Đồng bộ dữ liệu ngay"* button (`FR-08-01`), live step indicator & progress status when `RUNNING` (`FR-08-09`).
  - Latest Run Summary Card (`FR-08-10`): execution status (`Thành công` / `Thành công (có cảnh báo)` / `Thất bại`), feed quality assessment (`OQ-04`), duration, branches synced, raw vs. deduplicated unique products, duplicate & conflict counts (`OQ-03`), added/updated/missing counts, price changes recorded, and diagnostic warning/error details. Note: live GO! production sync remains disabled until `OQ-13` authorization is confirmed.
  - Synchronization History Table (`FR-08-11`): chronological log of past runs.
- **User Actions:** Start manual sync (`UC-01`), expand a historical sync run to view detailed counters/error logs.
- **Input Validation:** Button disabled while `RUNNING`; server returns `409 Conflict` on duplicate trigger (`BR-SYNC-03`).
- **Loading State:** Live polling indicator while sync is `RUNNING` and skeleton for history table.
- **Empty State:** *"Chưa có lịch sử đồng bộ"* with clear prompt to run the first sync.
- **Error State:** Clear red diagnostic callout explaining the failure (e.g., network timeout, HTTP `403`/`429`, incomplete XML) plus reassurance: *"Dữ liệu hiện có vẫn được bảo toàn nguyên vẹn."*
- **Desktop Behavior:** Summary + trigger panel at top; full-width sync history table below.
- **Mobile Behavior:** Stacked summary card + expandable history cards.
- **Offline Behavior:** *"Đồng bộ dữ liệu ngay"* disabled with offline notice.
- **Acceptance Criteria:** Satisfies `AC-D`, `AC-E`, `AC-H`, and `AC-J`; never exposes scheduling or cron controls (`BD-04`).

---

## SCR-08: Settings (`/settings`)

- **Purpose:** Configure personal shopping preferences (default intended branch, UI display options) and display transparent data provenance, privacy, and personal-use access guidance.
- **Related Functional Requirements:** `FR-02-01`..`FR-02-06`, `FR-03-03`
- **Displayed Information:**
  - *Chi nhánh mua sắm mặc định* selector populated from synced GO! branches (e.g., **GO! Nha Trang**), with explicit disclaimer that public feed reference prices are not verified for the selected branch (`BR-PROV-01`, `BR-PROV-02`).
  - Active Provider Info: `GO! Vietnam` (active), architecture note for future providers (`BD-07`).
  - Display Preferences: Toggle product image loading (*"Hiển thị hình ảnh sản phẩm từ nguồn"*, respecting `OQ-13`), default sort preference.
  - Security & Scope Notice: Personal-use deployment reminder (no authentication in V1.0 per `BD-02`; keep behind localhost/LAN/VPN/reverse-proxy auth per `NFR-13`).
- **User Actions:** Select/change default intended branch (`FR-02-03`), toggle image display preference, view synced branch list details (address, opening hours).
- **Input Validation:** Selected branch must exist in synced branches list.
- **Loading State:** Form skeleton.
- **Empty State:** If no branches have been synced yet, prompt to run initial synchronization on `SCR-07`.
- **Error State:** Inline save error alert with retry.
- **Desktop Behavior:** Clean single-column centered settings container (max-width 720px).
- **Mobile Behavior:** Full-width stacked form sections.
- **Offline Behavior:** Displays cached settings read-only with offline indicator.
- **Acceptance Criteria:** Changing default branch immediately updates active branch price resolution across `SCR-01`, `SCR-02`, and `SCR-03`, and defaults new shopping lists on `SCR-05`.
