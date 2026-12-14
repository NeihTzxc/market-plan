# MarketPlan V1.0 – Approved Requirements Baseline

**Baseline Version:** 1.1  
**Approval Date:** 2026-12-11  
**Lifecycle Phase:** Phase 03 Approved → Phase 04 Physical Database Design & REST API Contract  
**Status:** **Approved Baseline** (Production live GO! integration remains gated by `OQ-13`)

---

## 1. Baseline Summary

The Product Owner has formally approved Phase 03 Business Requirements & Functional Specification along with all seven fixed Business Decisions (`BD-01`–`BD-07`) and all thirteen Open Question resolutions (`OQ-01`–`OQ-13`). This baseline governs Phase 04 technical design and subsequent implementation phases.

All 81 original Functional Requirement identifiers (`FR-01-01`–`FR-08-12`), 18 Use Cases (`UC-01`–`UC-18`), 8 Screens (`SCR-01`–`SCR-08`), 15 Non-Functional Requirements (`NFR-01`–`NFR-15`), and 10 Acceptance Scenarios (`AC-A`–`AC-J`) are preserved with stable identifiers. Seven additional Business Rules (`BR-CAT-06`, `BR-PRICE-11`, `BR-PRICE-12`, `BR-PRICE-13`, `BR-SHOP-13`, `BR-SHOP-14`, `BR-SYNC-13`) were added to codify the approved `OQ-01`–`OQ-13` resolutions without renumbering existing rules.

---

## 2. Approved V1.0 Scope

### In Scope (V1.0)
- **Personal, Single-User Modular Monolith (`BD-02`):** FastAPI + SQLAlchemy 2 + SQLite (WAL + FTS5) + Vue 3 + TypeScript + Vuestic UI PWA, running in a single-server deployment on a trusted local/LAN/VPN environment.
- **GO! Vietnam Provider Adapter (`BD-07`):** Provider-extensible architecture with GO! Vietnam as the sole V1.0 provider, developed and tested against sanitized fixtures and synthetic data until `OQ-13` is cleared.
- **Independent Internal Taxonomy (`BD-03`, `OQ-01`, `OQ-02`):** 2-level initial Vietnamese grocery taxonomy (`CAT-01`–`CAT-13` + `CAT-00`) backed by self-referencing `parent_id` (cycle-free), decoupled from packaging attributes, preserving GO! source categories, with independent `auto_category_id` and `manual_category_id` storage, permanent manual precedence, and explicit Reset to Auto.
- **Deterministic Normalization & FTS5 Search:** Rule-based extraction of packaging type, package quantity, unit/total volume and weight, and dairy-specific attributes (`sugar_level`, `flavor`, `milk_processing`); Vietnamese accented/unaccented FTS5 search (`đ`/`Đ` normalized), barcode exact lookup, and comparable unit-price sorting (`VND/unit`, `VND/L`, `VND/kg`).
- **Transparent Price Management (`BD-01`, `BD-05`, `OQ-05`, `OQ-06`, `OQ-12`):** Strict separation of source reference prices (7-day stale indicator; distinct observation, change, and sync timestamps), manual branch-specific overrides (30-day stale indicator; never auto-expired), and 12-month observed reference price history retention.
- **Shopping Planner & Estimated Cost (`BD-06`, `OQ-07`, `OQ-08`, `OQ-09`, `OQ-10`):** Online-backed `DRAFT → SHOPPING → COMPLETED` lists scoped to one intended branch, fixed-point integer quantity storage (`scale = 1000`), duplicate catalog item quantity increment, manual non-catalog items, price snapshots preserved across sync, explicit preview-and-apply price refresh (skipping manual edits by default), completion warning for unchecked items, and honest incomplete-total disclosure.
- **Manual Synchronization (`BD-04`, `OQ-03`, `OQ-04`):** User-triggered manual sync only (no cron/schedulers), row-order-independent duplicate deduplication/merging and conflict logging, 80% count drop treated strictly as an anomaly warning (never destructive), `last_seen_at` tracking without hard-deleting missing products.

### Explicitly Out of Scope (Won't Have in V1.0)
- E-commerce checkout, ordering, payments, delivery tracking, vouchers, loyalty redemption.
- User authentication, accounts, roles, permissions, public Internet exposure without external protection (`BD-02`).
- Automatic/scheduled synchronization, cron jobs, distributed queues (`BD-04`).
- Budget limits, allocations, alerts, expense accounting, receipt reconciliation (`BD-06`).
- Additional supermarket providers beyond GO! Vietnam (`BD-07`).
- AI/LLM classification, PostgreSQL, Redis, Elasticsearch/Meilisearch, Kubernetes, microservices.
- Bypassing retailer authentication, request signing, CAPTCHAs, or anti-bot mechanisms.

---

## 3. Deferred Features (V1.1+)

| Feature | Requirement / Source | Target Version | Notes |
| --- | --- | --- | --- |
| Offline shopping list viewing & checklist toggling (IndexedDB + conflict sync) | `NFR-07`, `OQ-11` | **V1.1** | V1.0 requires online backend access; PWA keeps `/api/*` `NetworkOnly`. No offline sync tables or queues in V1.0. |
| Additional Vietnamese supermarket providers (Bách Hóa Xanh, Lotte Mart, WinMart) | `BD-07`, `FR-02-06`, `NFR-10` | **V1.1+** | Provider adapter contract and `providers` table preserve extensibility. |

---

## 4. Approved Decisions Register

All 7 Business Decisions (`BD-01`–`BD-07`) and all 13 Open Question resolutions (`OQ-01`–`OQ-13`) are formally recorded in [decision-log.md](./decision-log.md).

Key corrections applied to the Phase 03 draft baseline:
1. **Offline support (`OQ-11`):** Explicitly deferred to **V1.1**; V1.0 requires online backend connectivity.
2. **Price history retention (`OQ-06`):** Changed from indefinite retention to **12 months** (retaining current reference price, manual prices, and shopping list snapshots indefinitely).
3. **Duplicate source conflict resolution (`OQ-03`):** Replaced first-seen policy with deterministic, **XML row-order-independent** deduplication/merging, preserving previously valid values on conflict and using `Unknown` (`null`) for new conflicting products.
4. **Feed completeness (`OQ-04`):** Replaced the 80% "complete feed" assumption; 80% is now an **anomaly warning threshold only**, and missing products are tracked via `last_seen_at` rather than automatically marked inactive or out-of-stock.
5. **Quantity precision (`OQ-07`):** Standardized on fixed-point integer storage with scale **1000** (3 decimal places for weight-based items; whole selling units for packaged items).

---

## 5. External Dependencies & Repository Alignment Notes

### External Dependencies
- **GO! Vietnam (`sieuthi-go.vn`) Public Interfaces:** `/api/store-get-list-store`, `/shopping-feed.xml`, `/feeds/local-inventory.xml`, `/sitemap/categories.xml`. No public SLA exists; all ingestion must validate payloads defensively.
- **Phase 02 Sanitized Fixtures (`research/go_market/fixtures/`):** Used as the sole catalog data source during Phase 04 design and Phase 05 offline development/testing.

### Pre-Existing Phase 01 Documentation Alignment Notes
Inspection of Phase 01 documents (`README.md`, `docs/architecture.md`) identified two legacy Phase 01 phrases superseded by approved Phase 03 decisions:
- `README.md` (lines 3, 15, 181) and `docs/architecture.md` (lines 11, 23) mention "shopping budgets" / `budgets` module — superseded by **`BD-06`** (estimated shopping cost only; no budget management).
- `docs/architecture.md` (lines 25, 92–96) mentions `scheduled` background synchronization jobs under `backend/app/workers/` — superseded by **`BD-04`** (manual synchronization only; no scheduled workers in V1.0).

---

## 6. Remaining Technical Design Questions

Technical implementation details within the approved business boundaries are tracked in [docs/design/open-questions.md](../design/open-questions.md) (`TQ-01`–`TQ-16`), including:
- Product attribute storage strategy, price history cleanup mechanism & 12-month cutoff semantics, monetary rounding policy, quantity API representation, unit-price sorting precision, product lifecycle states, duplicate shopping item collected-status behavior, branch change behavior, price refresh conflict prevention, sync execution model & lock recovery, feed completeness evidence, FTS5 content sync strategy, settings persistence, and sync/conflict log retention.

---

## 7. Production Integration Blockers

| Blocker ID | Description | Impact | Gate Condition |
| --- | --- | --- | --- |
| **BLK-01 (`OQ-13`)** | **GO! Vietnam Source Data & Product Image Usage Authorization** | Blocks activating live production synchronization against `sieuthi-go.vn` and enabling remote GO! product image loading (`FR-03-03`). Does **not** block Phase 04 design or fixture-based development/testing. | Product Owner confirms acceptable legal/compliance authorization for personal non-commercial data usage and remote image rendering; production sync stays disabled behind `SOURCE_USAGE_NOT_AUTHORIZED` guard until explicitly enabled. |
