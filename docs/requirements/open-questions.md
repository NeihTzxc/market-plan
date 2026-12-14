# Resolved Open Questions & Assumptions Register – MarketPlan V1.0

**Document Version:** 1.1 (All 13 Phase 03 Open Questions Resolved by Product Owner)  
**Phase:** Phase 03 – Business Requirements & Functional Specification (Approved Baseline)  
**Date:** 2026-12-11  
**Purpose:** Record the Product Owner's approved resolutions for `OQ-01`–`OQ-13` and preserve the explicit assumptions register (`ASM-01`–`ASM-05`). For remaining Phase 04 technical design questions, see [docs/design/open-questions.md](../design/open-questions.md).

---

## 1. Resolution Summary Table (`OQ-01`–`OQ-13`)

| ID | Topic | Approval Status | Approved Resolution Summary |
| --- | --- | --- | --- |
| **OQ-01** | Category Hierarchy | **Approved** | Initial taxonomy has 2 levels (`CAT-01`–`CAT-13` + `CAT-00`); DB supports additional levels via self-referencing `parent_id`; prevent circular relationships; no Nested Set or Closure Table unless verified necessary. |
| **OQ-02** | Manual Category Precedence | **Approved** | Manual classification always takes precedence over auto-classification; support explicit **Reset to Auto**; sync/normalization preserves manual classifications; prefer independently storing `auto_category_id` and `manual_category_id`. |
| **OQ-03** | Duplicate Product Conflict | **Approved** | Deduplicate identical records; merge compatible non-conflicting fields; **do not** use first-seen ordering as authoritative conflict resolution; preserve previously observed valid prices/fields on conflict; use `Unknown` (`null`) for new products with conflicting prices; log conflicts; never create false price history events; results must be XML row-order independent. |
| **OQ-04** | Feed Completeness | **Approved** | 80% threshold is an **anomaly warning threshold only**; valid XML + acceptable count do not prove completeness; preserve existing data; maintain `last_seen_at`; never hard-delete or infer `out_of_stock` from missing records; only mark inactive with sufficient evidence or explicit user confirmation; failed/suspicious feeds must not cause destructive changes. |
| **OQ-05** | Manual Price Staleness | **Approved** | Display stale-price indicator after **30 days**; never auto-expire or delete manual prices; preserve original observation timestamp. |
| **OQ-06** | Price History Retention | **Approved** | Retain reference price history for **12 months** (not indefinitely); never delete current reference price, manual branch prices, shopping list price snapshots, or completed lists; no cron jobs or scheduled workers. |
| **OQ-07** | Shopping Quantity | **Approved** | Fixed-point integer storage (`quantity_scaled`) with system-wide scale **1000** (3 decimal places for weight-based quantities); whole selling units for packaged products; fractional allowed for weight-based products; no floating-point monetary calculations; reject unsupported precision instead of silently truncating. |
| **OQ-08** | Duplicate Shopping Item | **Approved** | Adding an existing catalog product to the same list increases its quantity (no duplicate catalog lines by default); preserve existing manually edited item prices; define collected-status behavior on increment and separate behavior for manual non-catalog items. |
| **OQ-09** | Shopping List Completion | **Approved** | Warn user when completing a list with unchecked items; allow completion after explicit confirmation; preserve historical list information. |
| **OQ-10** | Shopping List Price Refresh | **Approved** | Skip manually edited item prices by default; allow explicit user-controlled price refresh; display price changes before applying; never silently overwrite snapshots. |
| **OQ-11** | Offline Support | **Approved** | **Defer offline shopping list and checklist functionality to V1.1**; V1.0 requires online backend access; do not design/implement an offline sync engine for V1.0. |
| **OQ-12** | Reference Price Freshness | **Approved** | Display stale reference price indicator after **7 days**; never auto-delete or invalidate reference prices; distinguish price observation time, price change time, and synchronization time. |
| **OQ-13** | Data Usage Compliance | **Approved *(Production Blocker)*** | Continue technical design using sanitized fixtures and synthetic data; **production sync remains disabled** until source data usage permission is confirmed; never assume public accessibility equals authorization; never bypass access controls; never assume remote image usage is permitted. |

---

## 2. Detailed Approved Resolutions

For full side-by-side comparison of previous Phase 03 proposals versus approved resolutions and affected requirements/rules, see [decision-log.md](./decision-log.md).

- **OQ-01 (Category Hierarchy):** Replaces any ambiguity about fixed 2-level tables. `categories.parent_id` is nullable and self-referencing; application/DB validation prevents self-parenting and ancestor cycles (`BR-CAT-06`).
- **OQ-02 (Manual Category Precedence):** Replaces a single category column + boolean flag with independent `auto_category_id` and `manual_category_id` columns on `products`, resolving effective category as `COALESCE(manual_category_id, auto_category_id)` and supporting instant "Reset to Auto" by clearing `manual_category_id` (`BR-CAT-03`, `BR-SYNC-07`).
- **OQ-03 (Duplicate Product Conflict):** **Replaces the Phase 03 first-seen proposal.** Duplicate records for the same `(provider_id, source_product_id)` are grouped and reduced in a row-order-independent manner: identical fields deduplicate; non-conflicting optional fields merge; conflicting prices preserve the previously observed valid price (or yield `null` / `Unknown` for brand-new products); conflicts are logged in `sync_conflicts` without emitting false `product_price_history` events (`BR-SYNC-13`).
- **OQ-04 (Feed Completeness):** **Replaces the Phase 03 80% complete-feed proposal.** The 80% ratio against the previous comparable source feed count is strictly an anomaly warning threshold. Missing products retain their existing data and `last_seen_at` timestamp; they are never hard-deleted or inferred `out_of_stock` solely due to absence from a feed (`BR-SYNC-06`, `BR-SYNC-12`).
- **OQ-05 (Manual Price Staleness):** Manual branch prices never expire automatically; UI shows a staleness indicator when `observed_at` is older than 30 days (`BR-PRICE-12`).
- **OQ-06 (Price History Retention):** **Replaces the Phase 03 indefinite retention proposal.** Reference price history is retained for 12 months (`BR-PRICE-11`). Cleanup must not use cron jobs or scheduled workers (`BD-04`) and must never touch current reference prices, manual branch prices, or shopping list snapshots. Opportunistic cleanup after successful manual sync plus an optional maintenance operation is proposed for technical review in Phase 04 (`ADR-007`).
- **OQ-07 (Shopping Quantity):** **Refines the Phase 03 2-decimal proposal.** Uses fixed-point integer `quantity_scaled` with scale `1000` (3 decimal places). Packaged products require `quantity_scaled % 1000 == 0`; weight-based products allow fractional values up to 3 decimal places; unsupported precision is rejected with HTTP `422` (`BR-SHOP-12`). Exact API serialization and deterministic VND rounding are proposed in Phase 04 (`ADR-006`).
- **OQ-08 (Duplicate Shopping Item):** Enforced via partial unique index on `(shopping_list_id, product_id) WHERE product_id IS NOT NULL` (`BR-SHOP-13`). Re-adding an existing catalog product increments `quantity_scaled` and preserves manually edited prices. Collected-status behavior on increment is documented in [docs/design/open-questions.md](../design/open-questions.md).
- **OQ-09 (Shopping List Completion):** Completing a list with unchecked items returns a warning/confirmation requirement (`UNCHECKED_ITEMS_CONFIRMATION_REQUIRED`) unless explicitly confirmed (`BR-SHOP-14`).
- **OQ-10 (Shopping List Price Refresh):** Preview shows all catalog price diffs; manually edited items (`is_price_manually_edited = true`) are skipped by default unless explicitly opted in (`BR-SHOP-07`).
- **OQ-11 (Offline Support):** Explicitly moved to **V1.1** (`NFR-07`). V1.0 is online-only with `NetworkOnly` for `/api/*`.
- **OQ-12 (Reference Price Freshness):** 7-day staleness indicator based on `price_observed_at`, stored separately from `price_changed_at` and sync run timestamps (`BR-PRICE-13`).
- **OQ-13 (Data Usage Compliance):** Remains a **production integration blocker** (not a Phase 04 design blocker). Live sync stays disabled behind `SOURCE_USAGE_NOT_AUTHORIZED` until confirmed.

---

## 3. Explicit Assumptions Register

| ID | Assumption | Basis / Validation Needed |
| --- | --- | --- |
| **ASM-01** | GO! Vietnam will continue serving `/shopping-feed.xml`, `/feeds/local-inventory.xml`, and `/api/store-get-list-store` in their current Google Merchant RSS 2.0 and JSON formats if/when live sync is authorized (`OQ-13`). | Verified live on 2026-12-11; no SLA exists, so parser validation (`BR-SYNC-12`) and non-destructive failure handling (`BR-SYNC-05`) are mandatory. |
| **ASM-02** | Public feed reference prices (`store_code=01907506819954310833`) are sufficiently close to GO! Nha Trang (`site_code=130`) shelf prices to serve as a useful pre-trip baseline alongside manual overrides. | Unverified in Phase 02 due to gated branch APIs (`403`); user can spot-check manually via [research/go_market/README.md](../../research/go_market/README.md). |
| **ASM-03** | The exact store identity behind Google Business Profile `store_code=01907506819954310833` is **unverified** (only inferred from default SSR `storeSeo` GO! An Lạc). | Treated explicitly as unverified (`BR-PROV-02`); UI must never label it as a verified branch. |
| **ASM-04** | Personal User runs MarketPlan inside a trusted local/private network (`BD-02`, `NFR-13`) and triggers manual sync infrequently (`BD-04`). | Enforced operationally by manual-only sync and deployment documentation. |
| **ASM-05** | Rule-based packaging extraction and taxonomy rules cover the majority of high-frequency grocery items (verified 90/110 = 81.8% high-confidence and 38/38 = 100% milk cartons on Phase 02 samples), and remaining ambiguous products are safely handled via `unknown` + manual category override. | Verified on Phase 02 dairy/milk fixture; broader catalog coverage will be verified in Phase 05 unit tests. |
