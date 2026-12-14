# GO! Vietnam Data Source Feasibility Report

**Phase:** Phase 02 — Data Source Research & Proof of Concept  
**Assessment Verdict:** **CONDITIONAL GO**  
**Date:** 2026-12-11  

---

## 1. Executive Verdict: CONDITIONAL GO

Integrating GO! Vietnam (`https://sieuthi-go.vn/`) into MarketPlan is **feasible for core product discovery, packaging-level filtering (including milk cartons), unit-price comparison (VND/L, VND/kg), and shopping list budget estimation**, **subject to two verified constraints**:

1. **No unauthenticated branch-specific pricing for GO! Nha Trang:** The permitted public XML/JSON-LD feeds (`shopping-feed.xml`, `local-inventory.xml`, `/api/products-schema`) expose **11,992 unique products** with real titles, brands, EAN-13 barcodes, effective selling prices, and boolean availability — **but only for a single store code (`01907506819954310833`, almost certainly default flagship GO! An Lạc, `site_code=102`)**. Branch-scoped pricing and promotions for **GO! Nha Trang (`storeID=18`, `site_code=130`)** sit behind gated Next.js API routes (`401`/`403`) that require an active browser guest session and client-side request signature.
2. **No regular-vs-promotional price delta in public feeds:** Public feeds emit only the current effective selling price (`g:price`, verified on item `64190`: `129,000 VND` instead of the struck-through `135,000 VND`) with `0` `g:sale_price` fields and no The1 member-price fields.

Therefore, MarketPlan can proceed to **Phase 03** with **CONDITIONAL GO** if the product owner accepts using the public GO! national/default catalog feed as a **reference price baseline** (with optional manual local price override / manual import for GO! Nha Trang discrepancies) rather than guaranteed real-time GO! Nha Trang branch pricing.

---

## 2. Primary Use Case Validation: Milk Carton Discovery

### 2.1 Live GO! Search API vs. Public Catalog Evaluation

- **Live GO! Search Endpoint (`POST /api/search`):** **BLOCKED** programmatically — returns HTTP `401 Unauthorized` (`Auth.Unauthorized`) without an interactive browser session token, and `GET /search?keyword=...` returns empty SSR `pageProps: {}`. Therefore, GO!'s internal search ranking, multi-keyword matching, and diacritic sensitivity **cannot be verified programmatically without bypassing access controls** and remain marked **Unverified (Manual Browser Check Required)**.
- **Public Catalog Ground Truth (11,992 Unique Products from `/shopping-feed.xml`):** Evaluating the 8 required Vietnamese queries directly against GO!'s actual product titles reveals exactly why discovery on GO! is frustrating and how MarketPlan solves it:

| Query | Exact Substring Hits | All-Token Hits (Diacritics) | All-Token Hits (Diacritic-Folded) | Dairy Only (`4258`/`432`) | True Carton (`Thùng`) Hits | Key Discovery Finding |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `sữa` | 1,252 | 1,252 | 1,269 | 599 | 38 | 52% of matches are non-dairy (`sữa tắm`, `socola sữa`, etc.). |
| `sữa tươi` | 81 | 86 | 87 | 77 | 1 | **Misses almost all milk cartons** because Vinamilk, Dalatmilk, NutiMilk, and TH true Milk omit `"tươi"` in carton titles! |
| `sữa tươi thùng` | 0 | 1 | 1 | 1 | 1 | Only **1** carton matches (`Dalatmilk ít đường 180ml`); misses `Dalatmilk không đường/có đường`, all `Vinamilk Green Farm`, all `NutiMilk`, and all `TH true Milk` cartons. |
| `thùng sữa` | 0 | 38 | 38 | 33 | 38 | Captures all 38 milk/dairy/fruit-milk cartons, but mixes fresh milk with yogurt drinks, soy milk, fruit-milk, and Abbott Grow formula. |
| `sữa tươi không đường` | 0 | 10 | 10 | 10 | 0 | Misses `Lô 4 sữa tươi organic Vinamilk 100% khôngđường 180ml` unless spacing typos are handled, and misses all carton SKUs. |
| `sữa tươi 180ml` | 0 | 23 | 24 | 23 | 1 | Returns mostly 4-packs (`Lốc 4`/`Lô 4`) mixed with 1 carton. |
| `thùng sữa Vinamilk` | 0 | 3 | 3 | 3 | 3 | Only `Vinamilk Green Farm 180ml` (3 sugar variants) has carton SKUs (`483,000 VND`). Standard `Vinamilk 100%` has **no** carton SKU in the catalog. |
| `thùng sữa TH true MILK` | 0 | 7 | 7 | 6 | 7 | 3 pouches (`Thùng 48 bịch 220ml`, `446,000 VND`), 3 yogurt cartons (`Thùng 12 lốc ... 180ml x 4`, `377,000 VND`), 1 fruit-milk carton (`216,000 VND`). `TH true Milk 180ml` boxes have **no** carton SKU. |

### 2.2 Verified Proof: Carton Prices Do NOT Equal `Unit/Pack Price × Quantity`

Comparing real GO! SKUs from the exact same product lines on 2026-12-11 confirms that **multiplying pack/unit prices overestimates actual carton selling prices by 4,400–5,400 VND**:

| Product Line | Smaller Package SKU (Price) | Naively Multiplied Price | Actual GO! Carton SKU (Price) | Difference (Carton Savings) | Actual Carton Price / Liter |
| --- | --- | ---: | ---: | ---: | ---: |
| **Dalatmilk 180ml** (ít đường / không đường / có đường) | `Lốc 4` — **34,300 VND** (`47,639 VND/L`) | `12 × 34,300` = **411,600 VND** | `Thùng 12 lốc 4` (48×180ml = 8.64L) — **407,000 VND** | **-4,600 VND (-1.12%)** | **47,106 VND/L** |
| **Vinamilk Green Farm 180ml** (không đường / có đường / rất ít đường) | `Lô 4` — **40,700 VND** (`56,528 VND/L`) | `12 × 40,700` = **488,400 VND** | `Thùng 12 lô 4` (48×180ml = 8.64L) — **483,000 VND** | **-5,400 VND (-1.11%)** | **55,903 VND/L** |
| **TH true Milk 220ml Pouch** (nguyên chất / ít đường / có đường) | `Sữa bịch` (1×220ml) — **9,400 VND** (`42,727 VND/L`) | `48 × 9,400` = **451,200 VND** | `Thùng 48 bịch` (48×220ml = 10.56L) — **446,000 VND** | **-5,200 VND (-1.15%)** | **42,235 VND/L** |
| **NutiMilk không đường 180ml** | `Lô 4` — **34,700 VND** (`48,194 VND/L`) | `12 × 34,700` = **416,400 VND** | `Thùng 48` (48×180ml = 8.64L) — **412,000 VND** | **-4,400 VND (-1.06%)** | **47,685 VND/L** |

**Conclusion:** GO! explicitly sells true carton SKUs with independent carton pricing. When no carton SKU exists (e.g., standard Vinamilk 100% 180ml or TH true Milk 180ml boxes), MarketPlan must **never** fabricate a carton price by multiplying the 4-pack price.

---

## 3. Packaging Extraction Experiment Summary

Executed via [research/go_market/probe.py](file:///home/thiennguyen/Documents/Project/market-plan/research/go_market/probe.py) (`--offline` / `--live`) on **110 real GO! products** saved in [milk_catalog_sample.json](file:///home/thiennguyen/Documents/Project/market-plan/research/go_market/fixtures/milk_catalog_sample.json) (all 38 milk cartons plus 72 matching 4-packs, single units, and tricky edge cases):

- **High-Confidence Deterministic Extractions:** **90 / 110 (81.8%)** with **0 false positives** on manual audit:
  - `carton`: **38 / 38 (100%)** of real milk cartons accurately parsed (including `Thùng 12 lốc 4`, `Thùng 12 lô 4`, `Thùng 6 lô 4`, `Thùng 12 ... 180ml x 4`, and `Thùng 48/40/36/24/20`).
  - `pack`: **37** multipacks (`Lốc 4`, `Lô 4`, `Lốc 5`, `Lô 6`, including typos like `hộp100g`).
  - `box`: **7** single or multi-jar boxes (e.g., `Hộp 6 nước yến sào ... hũ 70ml` -> `6 × 70ml = 420ml`; `Sữa tươi Cô Gái Hà Lan hộp 965ml` -> `1 × 965ml`).
  - `pouch`: **6** single pouches (`Sữa bịch ... 220ml`, `túi 545g`).
  - `can`: **2** single cans (`lon 380g`).
- **Conservatively Flagged Ambiguous / Unknown:** **20 / 110 (18.2%)**:
  - Correctly rejected non-consumable `"Thùng đa năng Matsu lock 15 lít"` (storage bin, NOT a multi-unit carton).
  - Correctly refused to multiply piece-count cheese (`Phô mai Con Bò Cười 16 miếng 224g` and `8 Miếng Light 120g`), preserving `total_weight_g` without inventing a per-piece weight.
  - Correctly returned `package_type: "unknown"` when container words are absent from the title (e.g., `Sữa Vinamilk 100% không đường 1L`, `Sữa chua Dalatmilk có đường 500g`).

**Takeaway:** Pure deterministic rule-based extraction (zero AI/LLM) is highly reliable for Vietnamese supermarket packaging normalization, especially for carton/pack filtering and VND/L price comparison.

---

## 4. Data Source Strategy Evaluation

| Criterion | 1. Official Documented API | 2. Permitted Public Feeds & Endpoints (`/shopping-feed.xml`, `/feeds/local-inventory.xml`, `/api/store-get-list-store`, `/bang-san-pham`) | 3. Permitted HTML Extraction (SSR Pages) | 4. Manual Product Data Import (CSV/JSON / UI Entry) |
| --- | --- | --- | --- | --- |
| **Availability** | Does not exist (`/docs` is 404; no public developer program) | **Verified available today** (HTTP `200`, `robots.txt` allows `/`, 11,992 unique products + 45 stores) | Partially available (`/bang-san-pham` only; `/product/[alias]` and `/search` are CSR with empty SSR data) | Always available (user-maintained) |
| **Data Completeness** | N/A | **High for core fields** (ID, title, brand, barcode, effective price, URL, image, coarse category, boolean availability). Missing: original vs. sale price, nested subcategories, branch-specific prices. | **Low** (title, price, URL, image, top-level category only; no barcode, no brand, no description) | Dependent on user effort |
| **Data Accuracy** | N/A | **High for default store**, but unverified for GO! Nha Trang; requires deduplicating 995 duplicate XML rows and ignoring synthetic `g:quantity` | Medium (same single-store snapshot; no availability differentiation) | High when verified in-store by user |
| **Branch-Specific Pricing** | N/A | **No** (single `store_code=01907506819954310833` only) | **No** (defaults to GO! An Lạc) | **Yes** (user can record GO! Nha Trang shelf/receipt prices) |
| **Reliability** | N/A | **High** (standard Google Merchant / Local Inventory XML feeds maintained for Google Shopping SEO) | Medium (HTML structure may change; 274 pages to fetch vs. 2 XML files) | High (no external breakage) |
| **Maintenance Cost** | N/A | **Low** (stable standard `g:` XML namespace; 2 HTTP GET requests for full catalog + 1 GET for store directory) | Medium (HTML + JSON-LD parsing across 274 paginated pages) | High for large catalogs; low for favorite staples |
| **Access Restrictions** | Blocked (none offered) | **Permitted under `robots.txt`**; must remain strictly personal/non-commercial (ToS Sec. 12) and low-frequency (ToS Sec. 3.2.8) | Same ToS constraints; higher request volume (274+ requests vs. 3) | None |
| **Sync Feasibility** | N/A | **Very Easy** (single daily/manual sync downloads ~26 MB compressed XML in ~5–10 seconds, zero pagination loops) | Moderate (274 sequential requests with polite delays = ~7+ minutes) | Manual only |
| **Implementation Complexity** | N/A | **Low** (Python stdlib `xml.etree.ElementTree` + `httpx`, zero new dependencies) | Medium | Low |

### Recommended Strategy (Simplest Viable Approach)

**Primary Source: Option 2 (Permitted Public XML Feeds + Store Directory + Optional Static Category Mapping), complemented by lightweight Option 4 (Manual Price Override / Local Branch Entry).**

Specifically:
1. Sync catalog metadata and effective selling prices from `GET /shopping-feed.xml` (deduplicated by `g:id`).
2. Merge boolean stock availability (`in_stock` / `out_of_stock`) from `GET /feeds/local-inventory.xml` (discarding synthetic `g:quantity`).
3. Sync branch metadata (including GO! Nha Trang `storeID=18, site_code=130`) from `GET /api/store-get-list-store`.
4. Optionally enrich coarse `google_product_category` IDs using the 28-category mapping verified from `/sitemap/categories.xml` and `/bang-san-pham.html`.
5. Normalize packaging (`package_type`, `package_quantity`, `unit_volume_ml`, `unit_weight_g`, `total_volume_ml`, `total_weight_g`) deterministically in MarketPlan's backend, and support optional user-entered branch price overrides/notes so GO! Nha Trang shoppers can correct any regional price variance before or after visiting the store.

---

## 5. Facts vs. Assumptions vs. Unresolved Questions

### Verified Facts
- `sieuthi-go.vn` is a Next.js Pages Router app with CSR product/search/category pages and public XML/JSON-LD feeds.
- `robots.txt` allows `/` for all user agents.
- `GET /api/store-get-list-store` publicly returns all 45 branches including **GO! Nha Trang (`storeID=18`, `site_code=130`)**.
- `GET /shopping-feed.xml` and `GET /feeds/local-inventory.xml` publicly expose **11,992 unique products** (12,987 raw rows) with EAN-13 barcodes, brands, effective prices, and boolean availability for a single store code (`01907506819954310833`).
- `POST /api/search` (`401`), `POST /api/get-categories` (`403`), and `GET /api/order2-productDetailWeb` (`403`) enforce client-session/signature access controls.
- GO! sells true carton SKUs priced lower than multiplying 4-pack or single-unit prices (verified across Dalatmilk, Vinamilk Green Farm, TH true Milk, and NutiMilk).
- Rule-based packaging extraction achieved 90/110 high-confidence extractions (38/38 milk cartons) with 0 false positives and 20 safe `ambiguous`/`unknown` classifications.

### Assumptions (Explicitly Unverified)
- That Google Business Profile `store_code=01907506819954310833` corresponds specifically to **GO! An Lạc** (`storeID=21`, `site_code=102`), inferred from default SSR `storeSeo`.
- That GO! Nha Trang shelf prices are close enough to the default public feed baseline to be useful for pre-trip budget planning (typically +/- a few percent or identical for national FMCG dairy brands, except local promotions).

### Unresolved Questions (Require Manual Browser Verification or Business Decision)
1. **Branch Price Variance (GO! Nha Trang vs. GO! An Lạc):** How much do dairy/staple prices at GO! Nha Trang (`site_code=130`) differ from the default public feed (`store_code=01907506819954310833`)? (Can be checked in 2 minutes using the manual browser steps in [research/go_market/README.md](file:///home/thiennguyen/Documents/Project/market-plan/research/go_market/README.md).)
2. **Live GO! Search Engine Behavior:** Does GO!'s live `POST /api/search` handle Vietnamese diacritics or multi-keyword carton queries better/worse than token matching? (Blocked programmatically by `401`.)
3. **Feed Refresh Cadence:** How frequently does GO! regenerate `/shopping-feed.xml` and `/feeds/local-inventory.xml` (hourly vs. daily)? Observed `sitemap.xml` `lastmod` was 2 days prior (`2026-12-09`).
4. **Acceptable Scope for Promotions:** Is showing effective selling price (`g:price`) without original-price strikethrough or The1 loyalty member prices acceptable for MVP, or should manual promo entry be included?
