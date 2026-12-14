# GO! Vietnam Product Data Dictionary

**Phase:** Phase 02 — Data Source Research & Proof of Concept  
**Primary Verified Public Sources:**
1. `GET https://sieuthi-go.vn/shopping-feed.xml` (12,987 rows / 11,992 unique products)
2. `GET https://sieuthi-go.vn/feeds/local-inventory.xml` (12,987 rows / 11,992 unique products)
3. `GET https://sieuthi-go.vn/bang-san-pham/categories/<slug>/products-<slug>-<page>.html` (28 categories, 274 pages)
4. `GET https://sieuthi-go.vn/api/store-get-list-store` (45 branches)
5. `productsSeo` SSR sample on `/categories/sua-cac-loai-i.81` (15 featured items — documents internal schema only, not full catalog)

---

## 1. Attribute Availability Matrix

Availability classifications strictly reflect what is accessible via **unauthenticated, unsigned public interfaces** (noting where an attribute exists only in the gated internal API / SSR `productsSeo` sample).

| Attribute | Classification (Public Feeds) | Source Field(s) | Data Type | Representative Verified Value(s) | Notes & Limitations |
| --- | --- | --- | --- | --- | --- |
| **Product ID** | **Directly available** | `g:id` (`shopping-feed.xml`, `local-inventory.xml`) | String (numeric) | `"892001"`, `"2152644"`, `"64190"` | Stable numeric ID also embedded in URL suffix `-i.<id>`. Note: 995 duplicate rows exist in the raw XML feed and must be deduplicated by `g:id`. |
| **SKU** | **Unavailable** (public feeds) / **Directly available** (internal `productsSeo`) | Internal: `goldcodesv`; Public image URL heuristic: filename stem | String | Internal: `"00508401-1"` (Nescafé); Public image URL contains `01232200-2` | Public `/api/products-schema` puts the EAN barcode in `"sku"`. True GO! GOLD ERP SKU (`goldcodesv`) is only in the gated API / `productsSeo` sample. |
| **Barcode** | **Directly available** | `g:gtin` (`shopping-feed.xml`), `sku` (`products-schema`), `barcode` (internal) | String (EAN-13) | `"8938503131923"`, `"8934804027364"`, `"5099864010169"` | Present on 100% (`12,987 / 12,987`) of items in `shopping-feed.xml`. |
| **Product Name** | **Directly available** | `g:title` (`shopping-feed.xml`) | String | `"Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml"` | Prefer `g:title` over `products-schema` (`name` appends `" tại Siêu thị GO! - Giá rẻ mỗi ngày"`). Contains frequent typos and inconsistent naming (`lô 4` vs `lốc 4`, `khôngđường`, `hộp100g`). |
| **Category** | **Directly available** (coarse top-level only) | `g:google_product_category` (`shopping-feed.xml`) + `/bang-san-pham/categories/<slug>/...` | String (numeric Google taxonomy ID) / Slug | `"4258"` (`sua-cac-loai` — Sữa Các Loại); `"432"` (nutritional milk) | Only 28 top-level GO! categories (mapped to 25 Google taxonomy IDs) are publicly exposed. Subcategories/nested hierarchy are gated behind `POST /api/get-categories`. |
| **Brand** | **Directly available** | `g:brand` (`shopping-feed.xml`) | String | `"Dalat Milk (Việt Nam)"`, `"Grow Gold (Mỹ)"`, `"Siêu Thị GO!"` | Present on 100% of items (2,072 distinct values), often including origin in parentheses. Sometimes falls back to `"Siêu Thị GO!"` (1,262 items) or country name (`"Việt Nam"`, 711 items). |
| **Description** | **Directly available** | `g:description` (`shopping-feed.xml`) | String | `"TH True Milk là một công ty thuộc tập đoàn TH..."` | Mostly brand-level marketing boilerplate plus GO! tagline; rarely contains structured packaging specs. Internal `detail[]` specs (`Trọng lượng/Dung tích`) are only in gated product detail responses. |
| **Original Price** | **Unavailable** (public feeds) / **Directly available** (internal `productsSeo`) | Internal: `promotion_price` (when discounted) or `price` (when not discounted) | Integer (VND) | Internal item `64190`: `promotion_price = 135000`, `price = 129000` | **Important verified schema quirk:** In GO!'s internal JSON, `price` is the **current effective selling price** and `promotion_price` is the **higher struck-through regular price** (or `null` when no discount). Public `shopping-feed.xml` exposes only the single `g:price` (effective selling price) and **0** items have `g:sale_price`. |
| **Sale Price** | **Directly available** (as effective `g:price` only — cannot distinguish whether currently discounted) | `g:price` (`shopping-feed.xml`, `local-inventory.xml`) | String (`"<int> VND"`) | `"407000 VND"`, `"129000 VND"` (matches discounted `price` of item `64190`) | `g:sale_price` occurs on **0 / 12,987** items. Because `g:price` matches the active selling price (`129000` for Nescafé `64190` vs `135000` regular), public feeds provide the **effective checkout price** but cannot tell whether a discount is active. |
| **Currency** | **Directly available** | Suffix of `g:price` / `offers.priceCurrency` | String (ISO 4217) | `"VND"` | Always `VND`. |
| **Image URL** | **Directly available** | `g:image_link`, `g:additional_image_link` | URL String | `"https://cdn.go-vietnam.vn/thumb/240x240/sale-products/01232200-2.png?v=6"` | Primary image present on 100% of items; secondary image on 3,165 items. Subject to ToS Section 12 IP restrictions (do not redistribute commercially). |
| **Product URL** | **Directly available** | `g:link` (`shopping-feed.xml`) | URL String | `"https://sieuthi-go.vn/product/thung-12-loc-4-sua-tuoi-tiet-trung-dalatmilk-it-duong-180ml-31923-i.892001"` | Direct canonical URL to the official GO! product page. |
| **Package Type** | **Derivable from product name** | Derived from `g:title` | Enum String (`carton`, `pack`, `box`, `pouch`, `bottle`, `can`, `jar`, `bag`, `cup`, `unknown`) | `"carton"`, `"pack"`, `"pouch"`, `"box"`, `"unknown"` | Not an explicit field in either public feeds or internal `productsSeo`. Deterministically derivable when container/pack keywords (`Thùng`, `Lốc`, `Lô`, `Bịch`, `Hộp`, `Lon`, `Chai`) appear in `g:title`; otherwise `unknown`. |
| **Package Quantity** | **Derivable from product name** | Derived from `g:title` | Integer or `null` | `48` (from `Thùng 12 lốc 4` or `Thùng 48` or `Thùng 12 ... 180ml x 4`), `4` (from `Lốc 4`), `1` (single container) | High reliability on cartons and multipacks; ambiguous when title omits container or uses piece counts (`8 miếng 120g`). |
| **Unit Volume** | **Derivable from product name** | Derived from `g:title` (and internal `detail["Trọng lượng/Dung tích"]`) | Float (ml) or `null` | `180.0`, `220.0`, `110.0`, `965.0`, `1000.0` | Parsed from `ml`, `L`, `lít`. Missing-space typos like `hộp100g` require permissive boundary regex. |
| **Unit Weight** | **Derivable from product name** | Derived from `g:title` (and internal `detail["Trọng lượng/Dung tích"]`) | Float (g) or `null` | `100.0`, `380.0`, `1284.0` (from `1.284kg`) | Weight ranges on fresh produce (e.g., `(400-500g)`, `1-1.2kg`) and piece-count items (`8 miếng 120g`) must be flagged as ambiguous rather than guessed. |
| **Availability** | **Directly available** (single default store only) | `g:availability` in `local-inventory.xml` | Enum String | `"in_stock"` (12,427 rows), `"out_of_stock"` (560 rows) | **Do not use `shopping-feed.xml` availability** (hardcodes `in_stock` for all 12,987 rows). Use `local-inventory.xml` for boolean availability, and ignore its synthetic random `g:quantity` (`18..68`). |
| **Store ID** | **Directly available** (single fixed store code in feeds; 45 branches in store API) | `g:store_code` (feeds); `storeID`, `site_code` (`/api/store-get-list-store`) | String / Integer | Feed: `"01907506819954310833"`; GO! Nha Trang: `storeID=18`, `site_code=130`; GO! An Lạc: `storeID=21`, `site_code=102` | **Gap:** Public feeds only emit one Google store code (`01907506819954310833`) and do not provide a lookup table mapping Google store codes to `site_code`, nor per-branch catalog snapshots for GO! Nha Trang. |
| **Promotion** | **Unavailable** (public feeds) / **Directly available** (internal API) | Internal: `promotion_price`, `member_price`, `is_active_member_price`, `frame_campaign`, `gift`; Sitemaps: `/sitemap/campaign.xml`, `/sitemap/flash-sales.xml` | Object / Integer / Array | `member_price`, `frame_campaign[]`, `gift[]` | Not exposed in `shopping-feed.xml` or `local-inventory.xml`. Campaign and flash-sale landing URLs exist in sitemaps, but item-level promo details are CSR via gated endpoints. |

---

## 2. Observed Data Quality Issues

Verified directly on the 2026-12-11 catalog snapshot (`12,987` raw rows in `/shopping-feed.xml` and `/feeds/local-inventory.xml`):

1. **Duplicate Product Entries:** Exactly **995 duplicate rows** exist (`12,987` total rows vs. `11,992` unique `g:id` values — e.g., `g:id=259125` and `g:id=393152` each appear twice). Any ingestion pipeline must deduplicate on `g:id`.
2. **Inconsistent Vietnamese Naming Conventions:**
   - Multipacks alternate arbitrarily between `"Lốc 4"` and `"Lô 4"` (even within the same brand).
   - Identical fresh milk lines drop `"tươi"` or `"tiệt trùng"` inconsistently:
     - `Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml`
     - `Thùng 12 lốc 4 Sữa Dalatmilk không đường 180ml` (omits `"tươi tiệt trùng"`).
   - Missing spaces occur in real titles: `"khôngđường"` (`id=64762`), `"hộp100g"` (`id=2411579`).
   - Carton multipliers use at least three distinct syntaxes: `Thùng 48 ... 180ml`, `Thùng 12 lốc 4 ... 180ml`, and `Thùng 12 ... 180ml x 4`.
3. **Synthetic Stock Quantities in Local Inventory Feed:** `g:quantity` for `in_stock` items is uniformly distributed across `[18, 68]` and changes across consecutive requests 3 minutes apart. Only `g:availability` (`in_stock` vs `out_of_stock`, where `out_of_stock` always has `quantity=0`) is reliable.
4. **Generic Brand Placeholders:** `g:brand` contains `"Siêu Thị GO!"` (1,262 items), `"Việt Nam"` (711 items), and `"Trung Quốc"` (136 items) where manufacturer brand metadata was not entered.
5. **Misleading `products-schema` Brand & Title Fields:** `/api/products-schema` hardcodes `"brand": "GO!"` for every item and appends `" tại Siêu thị GO! - Giá rẻ mỗi ngày"` to every product name; `/shopping-feed.xml` is strictly superior.
