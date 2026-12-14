# GO! Vietnam Data Source Analysis

**Phase:** Phase 02 — Data Source Research & Proof of Concept  
**Target Website:** `https://sieuthi-go.vn/` (GO! Vietnam, operated by Công ty TNHH Dịch Vụ EB / Central Retail Vietnam)  
**Research Date:** 2026-12-11  

---

## 1. Website Architecture

Verified by inspecting `https://sieuthi-go.vn/`, its HTML responses, Next.js build manifest (`/_next/static/ltEuqD7PwLyNjQ-uW6sfw/_buildManifest.js`), and client bundles:

- **Web Framework:** Next.js (Pages Router) with server-side `getServerSideProps` (`__NEXT_DATA__` containing `__N_SSP: true`, `gssp: true`).
- **Rendering Strategy (Hybrid SSR + CSR):**
  - **Public SEO/directory routes & feeds** are rendered server-side or generated directly as XML/JSON: `/robots.txt`, `/sitemap.xml`, `/sitemap/categories.xml`, `/api/products-schema`, `/shopping-feed.xml`, `/feeds/local-inventory.xml`, and static HTML catalog index pages under `/bang-san-pham.html` and `/bang-san-pham/categories/<slug>/products-<slug>-<page>.html`.
  - **Interactive storefront pages** (`/`, `/categories/[categoryId]`, `/search`, `/product/[alias]`, `/list-stores`) are **client-side rendered (CSR)** for standard browser visitors (`isBot: false`). On initial SSR HTML:
    - `/` populates `storeSeo` (defaulting to **GO! AN LẠC**, `storeID=21`, `site_code=102`) and static directory links, while `categories`, `banners`, and `productsBestseller` are empty arrays (`[]`).
    - `/categories/sua-cac-loai-i.81` populates `storeSeo` and a generic 15-item `productsSeo` bestseller array (`category_id: 0`, starting with Heineken beer and Nescafé), **not** the actual milk category product list.
    - `/product/[alias]` returns `productSeo: {}` and placeholder `productSeoInfo.name: "Sản phẩm"` for standard non-bot requests (`isBot: false`).
    - `/search?keyword=sữa+tươi` returns empty `pageProps: {}`.
- **Backend API Layer:** Client-side pages call Next.js API proxy routes under `/api/*`, backed by Central Retail / GO! backend services (`cdn.go-vietnam.vn` for thumbnails/store images, `goapp-dev-mobileapp.centralretail.com.vn` for product assets).
- **No Official Public Developer API Documentation:** `GET /docs` returns HTTP `404 Not Found` (served by Angie reverse proxy), and no public developer portal or OpenAPI specification was found.

---

## 2. Verified Public Interfaces (Unauthenticated, Unsigned)

All endpoints below returned HTTP `200 OK` without login, cookies, session tokens, or request signatures.

| Interface | Method | Verified URL | Format | Observed Payload Size / Scope | Notes |
| --- | --- | --- | --- | --- | --- |
| Crawl Rules | `GET` | `https://sieuthi-go.vn/robots.txt` | `text/plain` | 67 bytes | `User-agent: *`, `Allow: /`, links to `sitemap.xml` |
| Store / Branch Directory | `GET` | `https://sieuthi-go.vn/api/store-get-list-store` | `application/json` | 45 branches (`APIVer: 1`) | Full store metadata incl. `storeID`, `site_code`, address, coordinates, hours, shipping rules |
| Sitemap Index | `GET` | `https://sieuthi-go.vn/sitemap.xml` | `text/xml` | 26,633 bytes | Links to categories, brands, campaigns, flash sales, catalogues, and per-category product sitemaps |
| Category Sitemap | `GET` | `https://sieuthi-go.vn/sitemap/categories.xml` | `text/xml` | 5,758 bytes (28 categories) | Top-level category slugs and numeric IDs (`-i.<id>`) |
| Google Shopping Feed | `GET` | `https://sieuthi-go.vn/shopping-feed.xml` (rewritten to `/api/feed.xml`) | `text/xml` (RSS 2.0 + `g:` ns) | ~23.3 MB, 12,987 rows (11,992 unique `g:id`) | Cleanest public product source: `g:id`, `g:title`, `g:brand`, `g:gtin`, `g:price`, `g:link`, `g:image_link`, `g:google_product_category`, `g:description`. **Single store code only** (`01907506819954310833`) |
| Local Inventory Feed | `GET` | `https://sieuthi-go.vn/feeds/local-inventory.xml` (rewritten to `/api/local-inventory-feed`) | `text/xml` (RSS 2.0 + `g:` ns) | ~2.88 MB, 12,987 rows (11,992 unique `g:id`) | Adds real `in_stock` (12,427) vs `out_of_stock` (560) availability. **Single store code only.** Note: `g:quantity` for `in_stock` items is a synthetic random integer `[18..68]` regenerated per request (see Section 5) |
| Schema.org Product List | `GET` | `https://sieuthi-go.vn/api/products-schema` | `application/json` (JSON-LD) | ~12.8 MB, 12,987 items | Explicitly advertised via `<link rel="alternate" type="application/ld+json">` on homepage. Lower quality than `shopping-feed.xml` (appends SEO suffix to titles and hardcodes `"brand": "GO!"`) |
| Static Catalog Directory | `GET` | `https://sieuthi-go.vn/bang-san-pham.html` & `/bang-san-pham/categories/<slug>/products-<slug>-<page>.html` | `text/html` + JSON-LD | 28 categories, 274 pages (50 items/page) | Maps each product directly to its GO! category slug and page number |

### Verified Example Requests & Responses

#### Example 1: Store Directory (`GET /api/store-get-list-store`)

```http
GET /api/store-get-list-store HTTP/1.1
Host: sieuthi-go.vn
User-Agent: MarketPlanResearch/0.1 (Personal Shopping Planner Phase 02 Research)
```

Response (`200 OK`, truncated to GO! Nha Trang entry):

```json
{
  "APIVer": 1,
  "message": [
    {
      "storeID": 18,
      "regionID": 2,
      "storeBuID": 1,
      "name": "GO! NHA TRANG",
      "name_tracking": "GO! NHA TRANG",
      "site_code": 130,
      "description": null,
      "openTime": "08:00",
      "closeTime": "22:00",
      "latitude": "12.25625",
      "longtitude": "109.17026",
      "image": "https://cdn.go-vietnam.vn/files/store/nha-trang-store.jpg",
      "address": "Trung tâm thương mại GO! Nha Trang, lô số 4, đường 19/5, Khu đô thị Vĩnh Điềm Trung, Phường Tây Nha Trang, Tỉnh Khánh Hòa, Việt Nam",
      "phoneNumber": "19001880",
      "hotline": "1900 1880",
      "statusSaleOnline": 1,
      "shippingConditionShort": "Miễn phí giao hàng trong bán kính 10km",
      "freeshipTotalAmount": "300000",
      "freeshipDistance": "10000",
      "deliveryLimited": "15000",
      "isShippingNationwideAvailable": true
    }
  ]
}
```

#### Example 2: Public Google Shopping Feed (`GET /shopping-feed.xml`)

```xml
<item>
  <g:id>892001</g:id>
  <g:title>Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml</g:title>
  <g:description>TH True Milk là một công ty thuộc tập đoàn TH...</g:description>
  <g:link>https://sieuthi-go.vn/product/thung-12-loc-4-sua-tuoi-tiet-trung-dalatmilk-it-duong-180ml-31923-i.892001</g:link>
  <g:image_link>https://cdn.go-vietnam.vn/thumb/240x240/sale-products/01232200-2.png?v=6</g:image_link>
  <g:additional_image_link>https://cdn.go-vietnam.vn/thumb/240x240/sale-products/H2-01232200-2.png?v=6</g:additional_image_link>
  <g:condition>new</g:condition>
  <g:availability>in_stock</g:availability>
  <g:price>407000 VND</g:price>
  <g:brand>Dalat Milk (Việt Nam)</g:brand>
  <g:gtin>8938503131923</g:gtin>
  <g:google_product_category>4258</g:google_product_category>
  <g:update_type>merge</g:update_type>
  <g:store_code>01907506819954310833</g:store_code>
  <g:quantity>99999</g:quantity>
</item>
```

---

## 3. Gated / Restricted Frontend API Endpoints (Blocked Without Session/Signature)

Inspection of the frontend client bundles (`_app-*.js`, `pages/product/[alias]-*.js`, `pages/list-stores-*.js`) revealed dedicated internal endpoints used by the web app after browser initialization:

| Endpoint | Method | Purpose Observed in Web Bundle | Unauthenticated Test Result | Access Control Mechanism |
| --- | --- | --- | --- | --- |
| `/api/get-categories` | `POST` | Branch-scoped category tree (`store: site_code`) | `200` with JSON body `{"code": "403", "name": "Forbidden", "message": "api client not found"}` | Requires `apiclientid`, `token` (from `/api/init`), and client hash `sign` |
| `/api/order2_listProduct` | `POST` | Paginated product listing by category/store | Not bypassed (same `apiclientid` + `token` + `sign` contract) | Requires `apiclientid`, `token`, and `sign` |
| `/api/order2-productDetailWeb` | `GET` | Branch-scoped product detail (`storeId: site_code`, `productId`) | HTTP `403` (`{"code": "403", "name": "Forbidden", "message": "api client not found"}`) | Requires `apiclientid`, `token`, and `sign` |
| `/api/search` | `POST` | Live product search / suggestions | HTTP `401` (`{"error": {"code": "Auth.Unauthorized", "message": "You are not authorized to perform this action."}}`) | Requires gateway guest/user Bearer token |
| `/api/save-store` | `POST` | Persists selected `siteCode` for session | Not called (session-gated) | Requires `apiclientid`, `token`, and `sign` |

**Research Compliance Decision:** Consistent with MarketPlan engineering rules, Phase 02 **did not** extract client signing salts or forge signatures/tokens to bypass these `401`/`403` controls. Programmatic testing stopped at the access-control boundary, and manual browser DevTools instructions are provided in [research/go_market/README.md](file:///home/thiennguyen/Documents/Project/market-plan/research/go_market/README.md).

---

## 4. Access, Legal, and Usage Constraints

1. **`robots.txt` (`https://sieuthi-go.vn/robots.txt`):**
   - Explicitly permits crawling (`User-agent: *`, `Allow: /`) and publishes `Sitemap: https://sieuthi-go.vn/sitemap.xml`.
   - No `Crawl-delay` directive is specified.
2. **Terms of Service (`https://sieuthi-go.vn/support/296-dieu-khoan-va-dieu-kien-su-dung-dich-vu`, embedding `https://branding.sieuthi-go.vn/en/policy/296-dieu-khoan-va-dieu-kien-su-dung-dich-vu.html`):**
   - **Section 12 (*Sở hữu trí tuệ* — Intellectual Property):** All displayed content, images, designs, logos, software, text, and source code belong to **Công ty TNHH Dịch Vụ EB**. It strictly prohibits any commercial business use, advertising, promotion, or third-party copying, modification, or distribution without written authorization.
   - **Section 3.2.8:** Prohibits interfering with or disrupting internet transmission or connected applications.
   - **Section 5.3–5.5 (*Giá cả*):** Explicitly warns that displayed online prices may occasionally contain system errors and are subject to confirmation/correction.
3. **Rate Limits & Anti-Bot Controls:**
   - No published rate-limit headers (`X-RateLimit-*`) were observed during conservative probing (1.5s inter-request delay).
   - No CAPTCHA or Cloudflare challenge blocked standard HTTPX requests on the public feeds, sitemaps, or `/api/store-get-list-store`.
   - Internal JSON API routes enforce client-session + request-signature checks (`401`/`403`), which must not be bypassed.
4. **Implication for MarketPlan:**
   - MarketPlan must remain **strictly personal, non-commercial, and self-hosted**, must not redistribute GO! product images/catalogs publicly, and must synchronize infrequently (e.g., manual trigger or once-daily conservative fetch of the public feed) to avoid server load.

---

## 5. Store & Branch Findings (Including GO! Nha Trang)

- **Branch Directory Available Publicly:** `GET /api/store-get-list-store` returns **45 active branches** across Vietnam, spanning `GO!` hypermarkets (`storeBuID=1`), `Big C` (`storeBuID=1`, e.g., Big C Mê Linh), and `mini go!` (`storeBuID=2`, e.g., mini go! Hòa Thành).
- **GO! Nha Trang Verified Metadata:**
  - `storeID`: `18`
  - `site_code`: `130`
  - `regionID`: `2` (Central Vietnam region alongside GO! Đà Nẵng `107`, GO! Huế `109`, GO! Quy Nhơn `129`, GO! Đà Lạt `126`, GO! Ninh Thuận `153`)
  - `name`: `GO! NHA TRANG`
  - `address`: `Trung tâm thương mại GO! Nha Trang, lô số 4, đường 19/5, Khu đô thị Vĩnh Điềm Trung, Phường Tây Nha Trang, Tỉnh Khánh Hòa, Việt Nam`
  - `openTime` / `closeTime`: `08:00` – `22:00`
  - `coordinates`: `12.25625, 109.17026`
  - `statusSaleOnline`: `1`
- **Critical Limitation — Single-Store Public Feeds:**
  - Every item in `/shopping-feed.xml`, `/feeds/local-inventory.xml`, and `/api/products-schema` is emitted for a **single** Google Business Profile store code: `01907506819954310833`.
  - Passing `?site_code=130` to `/feeds/local-inventory.xml` did **not** change `g:store_code` (`01907506819954310833`) or prices; it returned the same single-store feed.
  - Because default SSR `storeSeo` is **GO! AN LẠC** (`storeID=21`, `site_code=102`), the public XML/JSON-LD feeds almost certainly reflect the default/flagship store (GO! An Lạc, Ho Chi Minh City) rather than **GO! Nha Trang** (`site_code=130`).
  - **Branch-specific pricing & promotions** exist in the GO! web architecture (frontend passes `storeId: store.site_code` to `/api/order2-productDetailWeb` and `store: store.site_code` to `/api/get-categories`), **but cannot be fetched programmatically for GO! Nha Trang via unauthenticated public endpoints**.
  - **Synthetic `g:quantity` Caveat:** In `/feeds/local-inventory.xml`, all `560` `out_of_stock` items report `g:quantity = 0`, while all `12,427` `in_stock` items report a uniformly distributed random integer between `18` and `68` that changes on every request (e.g., product `2315244` changed from `18` to `33` within 3 minutes). Therefore, `g:availability` is useful as a boolean stock signal, while `g:quantity` must be ignored.
