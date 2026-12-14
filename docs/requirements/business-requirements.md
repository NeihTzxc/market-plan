# Business Requirements Document (BRD) – MarketPlan V1.0

**Document Version:** 1.1 (Approved Requirements Baseline)  
**Phase:** Phase 03 – Business Requirements & Functional Specification  
**Date:** 2026-12-11  
**Status:** **Approved by Product Owner** (`BD-01`..`BD-07` fixed; `OQ-01`..`OQ-13` resolved — see [decision-log.md](./decision-log.md) and [baseline.md](./baseline.md)).

---

## 1. Executive Summary

MarketPlan is a **personal supermarket shopping planner** (Progressive Web App + REST API Modular Monolith) designed to help an individual shopper discover supermarket products, filter by normalized packaging and product attributes, compare unit prices (per unit, liter, or kilogram), track observed price changes, organize shopping lists, and estimate total shopping cost before visiting a physical supermarket.

MarketPlan is explicitly **not an e-commerce platform**: online ordering, checkout, payments, delivery logistics, loyalty point redemption, and receipt accounting are out of scope.

In V1.0, MarketPlan integrates **GO! Vietnam (`https://sieuthi-go.vn/`)** as its sole supermarket provider while preserving an extensible provider adapter architecture for future Vietnamese supermarkets (e.g., Bách Hóa Xanh, Lotte Mart, WinMart).

---

## 2. Business Context & Problem Statement

Phase 02 research on GO! Vietnam ([go-market-feasibility-report.md](../research/go-market-feasibility-report.md)) confirmed the real-world friction shoppers face when planning supermarket trips:

| ID | Business Problem | Verified Evidence / Impact |
| --- | --- | --- |
| **BP-01** | **Inconvenient product discovery** | GO!'s public catalog mixes unrelated items in coarse buckets (e.g., `Sữa Các Loại` includes bird's nest drinks, cereal powder, cheese, soy milk, yogurt, and fresh milk). |
| **BP-02** | **Broad and inaccurate keyword search results** | Across 11,992 unique GO! products, `"sữa"` matches 1,252 items of which **653 (52.2%)** are non-dairy (`sữa tắm`, `socola sữa`, etc.); `"sữa tươi thùng"` matches only **1** carton because Vinamilk, Dalatmilk, NutiMilk, and TH true Milk omit `"tươi"` on most carton titles. |
| **BP-03** | **Lack of detailed product attribute filtering** | GO! provides no structured facets for packaging type, package quantity, volume/weight, or sugar level; product titles contain inconsistent terms (`Lốc 4` vs `Lô 4`) and spacing typos (`khôngđường`, `hộp100g`). |
| **BP-04** | **Difficulty distinguishing single units, multipacks, and cartons** | Single boxes/pouches, 4-packs, 1L containers, and 24/36/40/48-unit cartons are all mixed in the same category without a packaging taxonomy. |
| **BP-05** | **Difficulty comparing products with different package sizes** | Shoppers cannot sort by VND/liter or VND/kg to compare a 4-pack (`Lốc 4 × 180ml`) against a carton (`Thùng 12 lốc 4 × 180ml`) or pouch carton (`Thùng 48 × 220ml`). |
| **BP-06** | **Difficulty preparing shopping lists before visiting supermarkets** | Shoppers lack a personal, mobile-friendly checklist tied to an intended branch and reusable across repeat trips. |
| **BP-07** | **Uncertainty about estimated shopping expenses** | Without quantity × estimated price aggregation (and explicit flags for unpriced items), shoppers cannot reliably estimate checkout totals before entering the store. |
| **BP-08** | **Lack of product price history** | Retailer websites show only the current price; shoppers cannot observe whether an item's reference price recently increased or decreased. |

---

## 3. Business Objectives

| ID | Business Objective | Addresses | Success Indicator |
| --- | --- | --- | --- |
| **BO-01** | Deliver clean, hierarchical Vietnamese grocery discovery independent of retailer category quirks. | BP-01, BP-04 | Independent internal taxonomy covers all 28 GO! source categories without mixing packaging into category branches. |
| **BO-02** | Provide fast, accurate Vietnamese accented/unaccented, multi-keyword, barcode, and attribute-filtered product search. | BP-02, BP-03 | User finds all fresh milk cartons via category + packaging filter even when `"tươi"` is absent from the source title. |
| **BO-03** | Normalize packaging type, quantity, volume, weight, and category attributes deterministically without fabricating unknown data. | BP-03, BP-04 | Deterministic rules extract high-confidence attributes while leaving ambiguous fields explicitly `unknown`. |
| **BO-04** | Enable transparent unit-price comparison across comparable units (VND/unit, VND/L, VND/kg). | BP-05 | Comparable products sort accurately by normalized unit price without fabricating carton prices from unit prices. |
| **BO-05** | Manage reference prices transparently alongside branch-specific manual overrides and observed reference price history. | BP-07, BP-08 | Price provenance is always visible; manual branch overrides survive sync; observed reference changes are recorded once per change. |
| **BO-06** | Enable simple pre-trip shopping list planning, in-store checklists, and accurate estimated total cost calculation. | BP-06, BP-07 | User creates lists per intended branch, tracks collected items without reducing the estimated total, and sees explicit warnings for unpriced items. |
| **BO-07** | Support safe, user-initiated, idempotent catalog synchronization resilient to source errors and respectful of access constraints. | BP-01, BP-08 | Manual sync deduplicates source rows, preserves manual corrections/snapshots, and never destroys valid data on failure. |
| **BO-08** | Maintain personal-use simplicity, low operating cost, and provider extensibility within the Modular Monolith architecture. | All | Single-server SQLite deployment, zero new external services, zero unauthorized API bypasses. |

---

## 4. Approved Business Decisions (Fixed for V1.0)

The following seven decisions have been **explicitly approved by the Product Owner** and are binding across all V1.0 specifications:

| ID | Area | Approved Decision | Scope Alignment Note |
| --- | --- | --- | --- |
| **BD-01** | **Product Pricing** | Accept reference prices from the GO! public feed. Allow manual price overrides for individual supermarket branches. Never represent reference prices as verified branch-specific prices. | Directly addresses the Phase 02 single-store feed constraint. |
| **BD-02** | **User Scope** | Personal use only. No authentication, registration, user management, roles, or permissions in V1.0. Must not be publicly exposed to the Internet without external access protection (e.g., localhost, LAN/VPN, or reverse-proxy basic auth). | Enforced by `NFR-13`. |
| **BD-03** | **Product Categories** | Build an independent internal Vietnamese grocery taxonomy inspired by the product discovery experience of Bách Hóa Xanh. Preserve original source category information separately. Do not copy proprietary UI assets or assume access to Bách Hóa Xanh data. | Specified in [product-taxonomy.md](./product-taxonomy.md). |
| **BD-04** | **Data Synchronization** | Manual synchronization only, initiated explicitly by the user. No automatic synchronization, cron jobs, or scheduled background workers in V1.0. | Supersedes earlier Phase 01 generic mention of scheduled sync in `docs/architecture.md` for V1.0 scope. |
| **BD-05** | **Price History** | Maintain price change history based on actual observed reference prices from successful synchronization runs. | Unchanged prices must not create duplicate history entries (`BR-PRICE-06`). |
| **BD-06** | **Shopping Budget** | Calculate total estimated shopping cost only. Do **not** implement budget limits, budget allocations, budget buffers, overspending alerts, or financial/expense accounting features. | Supersedes earlier Phase 01 generic mention of budget management in `README.md` for V1.0 scope. |
| **BD-07** | **Supermarket Providers** | Integrate **GO! Vietnam only** in V1.0 while preserving an extensible provider adapter architecture for future retailers. Do not implement additional providers in V1.0. | Preserves `backend/app/providers/` modularity. |

---

## 5. Stakeholders & Actors

| Actor / System | Classification | Role in V1.0 |
| --- | --- | --- |
| **Personal User** | Primary Application Actor | Single household shopper (or up to 1–5 concurrent trusted personal devices) who triggers synchronization, browses/filters products, maintains manual branch price overrides and category corrections, and creates/uses shopping lists. |
| **GO! Vietnam (`sieuthi-go.vn`)** | External Data Provider (NOT an application user) | Public data source providing the store directory (`/api/store-get-list-store`), Google Shopping XML feed (`/shopping-feed.xml`), Local Inventory XML feed (`/feeds/local-inventory.xml`), category sitemap (`/sitemap/categories.xml`), and static catalog directory (`/bang-san-pham.html`). |

---

## 6. Phase 02 Research Constraints & Compliance Prerequisites

All V1.0 requirements explicitly incorporate the verified Phase 02 findings ([go-market-data-source.md](../research/go-market-data-source.md), [go-market-data-dictionary.md](../research/go-market-data-dictionary.md)):

### 6.1 Verified Technical Constraints
1. **Catalog Scale & Structure:** ~11,992 unique source products (12,987 raw XML rows containing **995 duplicates**), **45 supermarket branches**, and **28 top-level source categories** (mapped to 25 `google_product_category` IDs).
2. **Single-Store Reference Pricing:** Both `/shopping-feed.xml` and `/feeds/local-inventory.xml` emit a single fixed `g:store_code` (`01907506819954310833`). Although SSR defaults to GO! An Lạc (`site_code=102`), **the exact store identity of `01907506819954310833` is inferred, not verified**, and must never be displayed as verified for any branch (including GO! Nha Trang, `storeID=18`, `site_code=130`).
3. **Gated Internal APIs:** `/api/search` (`401`), `/api/get-categories` (`403`), `/api/order2_listProduct` (`403`), and `/api/order2-productDetailWeb` (`403`) enforce session/signature controls. MarketPlan **must never** bypass authentication, request signing, CAPTCHAs, anti-bot mechanisms, or rate limits.
4. **No Regular vs. Promotional Price Separation:** Public feeds expose only the single current effective selling price (`g:price`, with `0` `g:sale_price` fields). MarketPlan must not fabricate original or promotional prices (`BR-PRICE-07`).
5. **Unreliable Synthetic Inventory Quantities:** In `/feeds/local-inventory.xml`, `in_stock` items carry a random integer `g:quantity` in `[18..68]` regenerated per request; only boolean `g:availability` (`in_stock` vs `out_of_stock`, where `out_of_stock` has `0`) is valid.
6. **Carton Pricing Reality:** Verified milk cartons sell for 4,400–5,400 VND less than multiplying 4-pack or single-unit prices; MarketPlan must never synthesize carton prices from smaller package SKUs (`BR-PRICE-08`).

### 6.2 Permitted Usage & Legal Compliance Prerequisite
- **Public Accessibility ≠ Unrestricted License:** While `robots.txt` allows `/` (`User-agent: *`), GO! Vietnam's Terms of Service Section 12 (*Sở hữu trí tuệ*) asserts ownership over all displayed text, images, and content, and prohibits commercial use, advertising, or third-party redistribution without written authorization; Section 3.2.8 prohibits disrupting service infrastructure.
- **Pre-Production Compliance Gate (`OQ-13` — Production Integration Blocker):** Technical design and offline development continue using sanitized fixtures and synthetic data. Production synchronization against `sieuthi-go.vn` remains **disabled** until source data usage permission is confirmed. Public accessibility does not establish authorization, and remote product image usage (`FR-03-03`) must not be assumed permitted.

---

## 7. Scope Summary & MoSCoW Requirement Prioritization

### 7.1 Explicit Out of Scope (Won't Have in V1.0)
- E-commerce features (cart checkout, online ordering, payment, delivery tracking, vouchers).
- User authentication, accounts, RBAC, multi-tenant public hosting (`BD-02`).
- Automatic/scheduled background synchronization or cron jobs (`BD-04`).
- Budget limits, allocations, buffers, overspending alerts, receipt scanning/reconciliation, expense accounting (`BD-06`).
- Additional supermarket providers beyond GO! Vietnam (`BD-07`).
- AI/LLM classification, external search engines (Elasticsearch/Meilisearch), PostgreSQL, Redis, microservices.
- Automated bypassing of gated retailer APIs.

### 7.2 MoSCoW Priority Classification (Approved Baseline)

| Priority | Capabilities & Functional Requirements | Rationale |
| --- | --- | --- |
| **Must Have** | **Manual Sync & Ingestion:** `FR-08-01`..`FR-08-10`, `FR-08-12`<br>**Provider & Branch Context:** `FR-02-01`..`FR-02-06`<br>**Catalog & Attributes:** `FR-03-01`, `FR-03-02`, `FR-03-04`..`FR-03-11`<br>**Internal Categories:** `FR-04-01`..`FR-04-05`, `FR-04-07`<br>**Search & Core Filters:** `FR-05-01`..`FR-05-13`<br>**Pricing & History (12-month retention):** `FR-06-01`..`FR-06-10`<br>**Shopping Planner & Checklist (online V1.0):** `FR-07-01`..`FR-07-10`, `FR-07-14`<br>**Core Dashboard:** `FR-01-01`..`FR-01-05`, `FR-01-07` | Minimum complete workflow solving `BP-01`..`BP-08` and fulfilling all 7 approved decisions (`BD-01`..`BD-07`) and 13 open question resolutions (`OQ-01`..`OQ-13`). |
| **Should Have** | **Product Images (where permitted per `OQ-13`):** `FR-03-03`<br>**Category Management CRUD UI:** `FR-04-06`<br>**Category-Specific Attribute Filters (e.g., sugar level):** `FR-05-14`<br>**Previous Lists & Manual Non-Catalog Items:** `FR-07-11`, `FR-07-13`<br>**Sync Run History Log:** `FR-08-11`<br>**Dashboard Quick Category Links:** `FR-01-06` | High-value consumer usability features that strongly improve daily grocery planning without risking V1.0 core delivery. |
| **Could Have** | **Duplicate Previous Shopping Lists:** `FR-07-12` | Convenience enhancement for recurring shopping trips. |
| **Deferred to V1.1** | **Offline Stored Shopping List & Checklist Access:** `NFR-07` (`OQ-11`) | Explicitly deferred to V1.1; V1.0 requires online backend access without an offline sync engine. |
| **Won't Have (V1.0)** | Auth/RBAC (`BD-02`), Scheduled Sync (`BD-04`), Budget Limits & Alerts (`BD-06`), Receipt Reconciliation, Additional Retailers (`BD-07`), E-commerce Ordering, AI/LLM Extraction | Explicitly excluded by approved business decisions and architectural principles. |
