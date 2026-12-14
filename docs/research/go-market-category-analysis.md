# GO! Vietnam Category Hierarchy & Classification Analysis

**Phase:** Phase 02 — Data Source Research & Proof of Concept  
**Verified Sources:**
- `GET https://sieuthi-go.vn/sitemap/categories.xml` (28 top-level categories)
- `GET https://sieuthi-go.vn/bang-san-pham.html` (274 paginated static HTML pages across the same 28 categories)
- `GET https://sieuthi-go.vn/shopping-feed.xml` (25 distinct `g:google_product_category` IDs across 12,987 rows)
- Frontend bundle analysis (`convertApiToTreeDataCate` in `_app-*.js`)

---

## 1. Category Capabilities Summary

| Capability | Publicly Available (Unsigned) | Internal Gated API (`POST /api/get-categories`) | Evidence |
| --- | --- | --- | --- |
| **Category IDs** | Yes (top-level only, via URL suffix `-i.<id>`) | Yes | e.g., `sua-cac-loai-i.81` -> ID `81` |
| **Parent Category IDs** | No (flat 1-level list of 28 categories) | Likely yes (tree structure `family` / `subfam`) | `convertApiToTreeDataCate` in `_app-*.js` recursively maps `et.family \|\| et.subfam` into nested `children` |
| **Category Names** | Yes (slug + Vietnamese title on `/bang-san-pham/...`) | Yes (`name_vi`, `name_en`) | e.g., `"Sữa Các Loại"` |
| **Nested Categories** | No (public sitemap & `/bang-san-pham.html` expose top-level only) | Yes (observed in client tree builder, blocked by HTTP `403` without session+sign) | Cannot enumerate child subcategories programmatically without gated API |
| **Category URLs** | Yes | Yes | `https://sieuthi-go.vn/categories/sua-cac-loai-i.81` |
| **Product Counts** | Derivable (from `/bang-san-pham.html` page count × 50, or `shopping-feed.xml` grouping by `g:google_product_category`) | Unknown (blocked by `403`) | `sua-cac-loai`: 18 pages in `/bang-san-pham.html`, 853 rows in `gcat=4258` |
| **Pagination** | Yes on `/bang-san-pham/categories/<slug>/products-<slug>-<page>.html` (50 items/page) and per-category sitemaps | Yes (via gated `POST /api/order2_listProduct`) | Verified 274 static pages total across 28 categories |

---

## 2. Verified Top-Level Category Hierarchy (All 28 Public Categories)

Cross-referenced between `/sitemap/categories.xml`, `/bang-san-pham.html`, and `/shopping-feed.xml`:

| GO! Cat ID | Slug | Approximate Vietnamese Name | Static Directory Pages (50/page) | Mapped `google_product_category` (Observed Feed Rows) |
| --- | --- | --- | --- | --- |
| `68` | `cham-soc-ca-nhan` | Chăm Sóc Cá Nhân | 42 | `495` (2,093) |
| `65` | `banh-keo-cac-loai` | Bánh Kẹo Các Loại | 36 | `4302` (1,761) |
| `71` | `do-dung-gia-dinh` | Đồ Dùng Gia Đình | 24 | `626` (1,182) |
| `66` | `do-uong-cac-loai` | Đồ Uống Các Loại | 22 | `423` (853) + `499654` (238, alcohol/beer) |
| **`81`** | **`sua-cac-loai`** | **Sữa Các Loại (Dairy & Milk)** | **18** | **`4258` (853)** |
| `83` | `nguyen-lieu-gia-vi` | Nguyên Liệu - Gia Vị | 18 | `4296` (864) |
| `84` | `gao-mi-bun` | Gạo - Mì - Bún | 18 | `4286` (858) |
| `86` | `thuc-pham-dong-mat` | Thực Phẩm Đông Mát | 12 | `4248` (1,142, shared with prepared/chilled foods) |
| `67` | `cham-soc-nha-cua` | Chăm Sóc Nhà Cửa | 12 | `2333` (575) |
| `72` | `do-dung-nha-bep` | Đồ Dùng Nhà Bếp | 10 | `666` (494) |
| `76` | `thoi-trang` | Thời Trang | 10 | `166` (465) |
| `69` | `cham-soc-cho-be` | Chăm Sóc Cho Bé | 9 | `536` (356) + `432` (49, infant/nutritional milk) |
| `64` | `xuc-xich-do-hop` | Xúc Xích - Đồ Hộp | 8 | Shared across `4248` / `4296` |
| `73` | `do-dien-gia-dung` | Đồ Điện Gia Dụng | 5 | `2268` (214) |
| `50` | `uu-dai-giang-sinh` | Ưu Đãi Giáng Sinh (Seasonal) | 5 | Mixed (`922`, etc.) |
| `70` | `khan-giay-ve-sinh` | Khăn Giấy - Vệ Sinh | 4 | `2364` (171) |
| `85` | `mon-an-nhanh` | Món Ăn Nhanh | 4 | Shared with `4248` |
| `82` | `banh-mi` | Bánh Mì | 3 | `4264` (107) |
| `79` | `rau-cu-nam` | Rau Củ - Nấm | 3 | `4272` (133) |
| `89` | `thuy-hai-san` | Thủy Hải Sản | 2 | `4254` (83) |
| `80` | `trai-cay` | Trái Cây | 2 | `4267` (61) |
| `74` | `hoa-tuoi-hat-giong` | Hoa Tươi - Hạt Giống | 1 | `3426` (28) |
| `58` | `gio-qua-tet` | Giỏ Quà Tết (Seasonal) | 1 | `922` (254) |
| `87` | `thit-heo` | Thịt Heo | 1 | `4253` (114, shared with beef/poultry) |
| `88` | `thit-gia-cam` | Thịt Gia Cầm | 1 | Shared with `4253` |
| `90` | `trung` | Trứng | 1 | `4260` (16) |
| `77` | `thit-bo` | Thịt Bò | 1 | Shared with `4253` |
| `75` | `cham-soc-thu-cung` | Chăm Sóc Thú Cưng | 1 | `2` (23) |

---

## 3. Deep Dive: Milk & Dairy Classification Limitations

Inspection of `sua-cac-loai` (ID `81`, `google_product_category=4258`, 853 rows) and cross-category `"sữa"` matches (`1,252` unique products across the full feed) reveals four major classification weaknesses on GO!:

1. **Broad, Heterogeneous Dairy Bucket (`sua-cac-loai` / `4258`):**
   - `Sữa Các Loại` mixes completely unrelated product types together with fresh milk:
     - **Bird's nest drinks** (`Hộp 6 nước yến sào Thiên Hoàng Plus 18% hũ 70ml` — literally item #1 on page 1 of `Sữa Các Loại`!)
     - **Instant cereal powders** (`Bột ngũ cốc Nutifood Värna đông trùng hạ thảo 400g`)
     - **Cheese** (`Phô mai Gouda`, `Phô Mai Con Bò Cười 8 Miếng Light 120g`)
     - **Yogurt & probiotic drinks** (`Sữa chua Dalatmilk 500g`, `Lốc 5 sữa chua men sống Probi`)
     - **Soy & plant milk** (`Lô 6 sữa đậu nành Fami Canxi hộp 200ml`, `Thùng 20 sữa Sahmyook đậu đen óc chó`)
     - **Condensed milk** (`Sữa đặc Ngôi Sao Phương Nam hộp 1.284kg`)
     - **Fresh / UHT milk** (single pouches, 1L cartons, 4-packs, and 48-unit cartons)
2. **Dairy Products Leak Into Other Categories:**
   - **Pediatric/nutritional milk cartons** such as `Thùng 12 sữa Abbott Grow Gold hương vani hộp 180ml x 4` live in `google_product_category=432` (49 items, under baby care/nutrition), NOT `4258`.
   - **Fruit-milk beverage cartons** such as `Thùng 24 chai sữa trái cây TH True Juice Milk dâu 300ml` and `Thùng 24 chai sữa trái cây Nutriboost dâu sữa yến mạch 297ml` live in `google_product_category=423` (`Đồ Uống Các Loại`), NOT `4258`.
   - **Tet/seasonal condensed milk** (`Sữa đặc Ngôi Sao Phương Nam xanh lá hộp giấy 1284g`) appears in `922` (`Giỏ Quà Tết`).
3. **Heavy Keyword Pollution for `"sữa"` Across Non-Food Categories:**
   - Out of **1,252 unique products** containing `"sữa"` in `g:title`, **653 (52.2%) are outside dairy categories (`4258` and `432`)**, including:
     - `495` (Personal Care): **353** items (`sữa tắm` body wash, `sữa rửa mặt` facial cleanser).
     - `4302` (Confectionery): **144** items (`socola sữa`, `bánh sữa`, `kẹo sữa`).
     - `536` (Baby Care): **59** items (bottles, wipes, baby products).
4. **Zero Packaging-Level Taxonomy:**
   - GO! provides **no category or facet** separating single boxes/pouches, 4-packs (`Lốc 4` / `Lô 4`), 1L cartons, and full wholesale cartons (`Thùng 24`/`36`/`40`/`48`). All packaging tiers sit mixed inside `sua-cac-loai`.
   - Consequently, MarketPlan **must** derive structured `package_type`, `package_quantity`, and normalized `total_volume_ml` / `total_weight_g` internally during catalog normalization rather than relying on GO!'s category tree.
