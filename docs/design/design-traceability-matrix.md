# Design Traceability Matrix – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Mapping:** `Business Decision / OQ -> Functional Requirement -> Business Rule -> Database Entity -> API Endpoint -> Technical Design -> Acceptance Criteria -> Planned Test Case`  
**Convention:** `N/A` indicates no direct relationship applies.

---

## 1. Approved Business Decisions & Open Question Resolutions Coverage

| Decision / OQ | Functional Req(s) | Business Rule(s) | Database Entity | API Endpoint(s) | Technical Design / ADR | Acceptance Criteria | Planned Test(s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **BD-01** (Pricing) | `FR-02-05`, `FR-03-06`, `FR-06-01`–`04`, `FR-06-10` | `BR-PRICE-02`–`04`, `BR-PRICE-10`, `BR-PROV-01`, `BR-SYNC-08` | `products`, `manual_branch_prices` | `GET /products*`, `PUT/DELETE /products/{id}/manual-prices/{branch_id}` | `database-design.md`, `api-contract.md` | `AC-B` | `T-DB-04`, `T-SYNC-05`, `T-PRICE-04` |
| **BD-02** (Personal Scope) | `NFR-01`, `NFR-13` | `NFR-13` | *No user/auth tables* | *No auth endpoints* | `system-architecture.md` (Trust Boundary) | N/A (Security boundary) | `T-API-01` |
| **BD-03** (Taxonomy) | `FR-04-01`–`07`, `FR-05-05`, `FR-05-07`, `FR-05-14` | `BR-CAT-01`, `BR-CAT-02`, `BR-CAT-04` | `categories`, `source_category_mappings`, `products` | `GET/POST/PATCH /categories*`, `GET /products` | `database-design.md`, `product-normalization-design.md`, `ADR-002`, `ADR-003` | `AC-A`, `AC-H` | `T-DB-02`, `T-SRCH-05` |
| **BD-04** (Manual Sync) | `FR-01-07`, `FR-08-01` | `BR-SYNC-01`, `BR-SYNC-02` | `sync_runs` (`trigger_type='manual'`) | `POST /sync/runs`, `GET /sync/runs*` | `synchronization-design.md`, `ADR-009` | `AC-E`, `AC-J` | `T-SYNC-01`, `T-SYNC-06` |
| **BD-05** (Price History) | `FR-06-05`, `FR-06-06`, `FR-08-08` | `BR-PRICE-05`, `BR-PRICE-06` | `product_price_history` | `GET /products/{id}/price-history` | `database-design.md`, `synchronization-design.md`, `ADR-007` | `AC-D` | `T-PRICE-01` |
| **BD-06** (Est. Cost Only) | `FR-01-05`, `FR-07-08` | `BR-SHOP-10` | `shopping_lists`, `shopping_list_items` (*no budget tables*) | `GET /shopping-lists*`, `GET /dashboard` | `database-design.md`, `unit-price-calculation.md` | `AC-F`, `AC-G` | `T-SHOP-03` |
| **BD-07** (GO! Only V1.0) | `FR-02-01`, `FR-02-06`, `NFR-10` | `BR-PROV-03` | `providers`, `branches` | `GET /providers*`, `GET /branches/{id}` | `provider-adapter-design.md`, `system-architecture.md` | `AC-J` | `T-SYNC-01` |
| **OQ-01** (Hierarchy) | `FR-04-01`, `FR-04-06` | `BR-CAT-06` | `categories` (`parent_id`) | `GET/POST/PATCH /categories*` | `database-design.md`, `ADR-003` | `AC-A` | `T-DB-02` |
| **OQ-02** (Manual Cat) | `FR-04-04`, `FR-08-07` | `BR-CAT-03`, `BR-SYNC-07` | `products` (`auto_category_id`, `manual_category_id`, `effective_category_id`) | `PUT/DELETE /products/{id}/category` | `database-design.md`, `ADR-003` | `AC-H` | `T-DB-03`, `T-SYNC-05` |
| **OQ-03** (Dup Conflicts) | `FR-08-06`, `FR-08-08`, `FR-08-10` | `BR-SYNC-04`, `BR-SYNC-13` | `sync_conflicts`, `products`, `product_price_history` | `GET /sync/runs/{id}/conflicts` | `product-normalization-design.md`, `synchronization-design.md`, `ADR-004` | `AC-J` | `T-SYNC-02`, `T-SYNC-03` |
| **OQ-04** (Feed Quality) | `FR-01-01`, `FR-08-03`, `FR-08-05`, `FR-08-12` | `BR-SYNC-05`, `BR-SYNC-06`, `BR-SYNC-12` | `sync_runs` (`feed_quality`), `products` (`last_seen_at`, `lifecycle_status`) | `GET /sync/runs/{id}` | `synchronization-design.md`, `ADR-005` | `AC-E` | `T-SYNC-04` |
| **OQ-05** (Manual Stale 30d) | `FR-06-03`, `FR-06-10` | `BR-PRICE-12` | `manual_branch_prices` (`observed_at`) | `GET/PUT /products/{id}/manual-prices*` | `data-lifecycle.md`, `api-contract.md` | `AC-B` | `T-PRICE-04` |
| **OQ-06** (12m Retention) | `FR-06-05`, `FR-06-06` | `BR-PRICE-11` | `product_price_history`, `sync_runs` | `GET /products/{id}/price-history`, `POST /maintenance/price-history-cleanup` | `data-lifecycle.md`, `synchronization-design.md`, `ADR-007` | `AC-D` | `T-PRICE-02`, `T-PRICE-03` |
| **OQ-07** (Fixed-Point Qty) | `FR-07-04`, `FR-07-05`, `FR-07-08`, `FR-07-13` | `BR-SHOP-02`, `BR-SHOP-04`, `BR-SHOP-12` | `shopping_list_items` (`quantity_scaled`, `quantity_mode`) | `POST/PATCH /shopping-lists/{id}/items*` | `unit-price-calculation.md`, `ADR-006` | `AC-F` | `T-DB-05`, `T-SHOP-02` |
| **OQ-08** (Dup List Item) | `FR-07-04`, `FR-07-13` | `BR-SHOP-13` | `shopping_list_items` (partial unique index) | `POST /shopping-lists/{id}/items` | `database-design.md`, `api-contract.md` | `AC-F` | `T-DB-06`, `T-SHOP-01` |
| **OQ-09** (Complete Warn) | `FR-07-10`, `FR-07-11` | `BR-SHOP-09`, `BR-SHOP-14` | `shopping_lists` (`status`, `completed_at`) | `POST /shopping-lists/{id}/complete` | `api-contract.md`, `data-lifecycle.md` | `AC-F` | `T-DB-07`, `T-SHOP-05` |
| **OQ-10** (Price Refresh) | `FR-07-07`, `FR-07-14` | `BR-SHOP-06`, `BR-SHOP-07` | `shopping_list_items` (`is_price_manually_edited`) | `POST /shopping-lists/{id}/price-refresh/preview`, `.../apply` | `api-contract.md`, `ADR-010` | `AC-C` | `T-SHOP-04` |
| **OQ-11** (Offline) | `NFR-07` *(Deferred to V1.1)* | N/A *(Deferred to V1.1)* | *None in V1.0* | *Online-only in V1.0* | `docs/requirements/baseline.md` | N/A *(Deferred to V1.1)* | N/A *(V1.1)* |
| **OQ-12** (Ref Stale 7d) | `FR-06-02`, `FR-06-10` | `BR-PRICE-13` | `products` (`price_observed_at`, `price_changed_at`) | `GET /products*` | `database-design.md`, `api-contract.md` | `AC-D` | `T-PRICE-01`, `T-PRICE-04` |
| **OQ-13** (Compliance) | `FR-03-03`, `FR-08-01` | `BR-SYNC-11` | `app_settings` (`show_remote_images=0`) | `POST /sync/runs` (`403`), `GET/PATCH /settings` | `provider-adapter-design.md`, `ADR-011` | N/A *(Production Blocker)* | `T-SYNC-07` |

---

## 2. Functional Module Traceability (All 81 V1.0 Requirements `FR-01-01`–`FR-08-12`)

| Module | Functional Reqs Covered | Business Rules | Database Entities | API Endpoints | Design Docs | ACs | Planned Tests |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **01 Dashboard** | `FR-01-01`–`FR-01-07` (7) | `BR-SYNC-01`–`03`, `BR-SYNC-06`, `BR-SYNC-10`, `BR-SHOP-01`, `BR-SHOP-04`, `BR-SHOP-08`–`11`, `BR-CAT-01` | `products`, `sync_runs`, `shopping_lists`, `shopping_list_items`, `categories`, `branches`, `app_settings` | `GET /dashboard`, `POST /sync/runs` | `api-contract.md`, `system-architecture.md` | `AC-A`, `AC-E`, `AC-F`, `AC-G`, `AC-J` | `T-API-01`, `T-SHOP-03` |
| **02 Provider** | `FR-02-01`–`FR-02-06` (6) | `BR-PROV-01`–`03`, `BR-PRICE-03`, `BR-PRICE-10`, `BR-SHOP-01`, `BR-SYNC-11` | `providers`, `branches`, `app_settings` | `GET /providers`, `GET /providers/{id}/branches`, `GET /branches/{id}`, `GET/PATCH /settings` | `provider-adapter-design.md`, `database-design.md` | `AC-B`, `AC-J` | `T-DB-01`, `T-API-01` |
| **03 Catalog** | `FR-03-01`–`FR-03-11` (11) | `BR-PRICE-01`, `BR-PRICE-07`–`10`, `BR-CAT-01`–`02`, `BR-CAT-05`, `BR-PROV-01`–`02`, `BR-SHOP-02`–`05`, `BR-SYNC-11` | `products`, `categories`, `manual_branch_prices`, `app_settings` | `GET /products`, `GET /products/{id}`, `POST /shopping-lists/{id}/items` | `database-design.md`, `product-normalization-design.md`, `unit-price-calculation.md` | `AC-A`, `AC-B`, `AC-C`, `AC-D`, `AC-F`, `AC-I` | `T-DB-01`, `T-DB-04`, `T-SRCH-05`, `T-SRCH-06` |
| **04 Categories** | `FR-04-01`–`FR-04-07` (7) | `BR-CAT-01`–`06`, `BR-SYNC-07` | `categories`, `source_category_mappings`, `products`, `products_fts` | `GET/POST/PATCH /categories*`, `PUT/DELETE /products/{id}/category` | `database-design.md`, `product-normalization-design.md`, `ADR-003` | `AC-A`, `AC-H` | `T-DB-02`, `T-DB-03`, `T-SYNC-05` |
| **05 Search & Filter** | `FR-05-01`–`FR-05-14` (14) | `BR-SEARCH-01`–`03`, `BR-CAT-01`, `BR-CAT-05`, `BR-PRICE-01`, `BR-PRICE-09`–`10`, `BR-PROV-01`, `BR-SYNC-11` | `products`, `products_fts`, `categories`, `manual_branch_prices` | `GET /products`, `GET /products/facets` | `search-design.md`, `index-strategy.md`, `unit-price-calculation.md`, `ADR-002`, `ADR-008` | `AC-A`, `AC-B`, `AC-I`, `AC-J` | `T-SRCH-01`–`07`, Performance Plan |
| **06 Pricing** | `FR-06-01`–`FR-06-10` (10) | `BR-PRICE-01`–`13`, `BR-PROV-01` | `products`, `manual_branch_prices`, `product_price_history`, `sync_runs` | `GET /products/{id}/price-history`, `GET/PUT/DELETE /products/{id}/manual-prices*`, `POST /maintenance/price-history-cleanup` | `database-design.md`, `unit-price-calculation.md`, `data-lifecycle.md`, `ADR-007` | `AC-B`, `AC-D`, `AC-I` | `T-PRICE-01`–`04` |
| **07 Shopping Planner** | `FR-07-01`–`FR-07-14` (14) | `BR-SHOP-01`–`14`, `BR-PRICE-01`–`02`, `BR-PRICE-10`, `BR-PROV-01` | `shopping_lists`, `shopping_list_items`, `branches`, `products`, `manual_branch_prices` | All 13 `/shopping-lists*` endpoints | `database-design.md`, `unit-price-calculation.md`, `api-contract.md`, `ADR-006`, `ADR-010` | `AC-B`, `AC-C`, `AC-F`, `AC-G` | `T-DB-05`–`07`, `T-SHOP-01`–`05` |
| **08 Data Sync** | `FR-08-01`–`FR-08-12` (12) | `BR-SYNC-01`–`13`, `BR-PRICE-01`, `BR-PRICE-04`–`07`, `BR-PRICE-11`, `BR-CAT-01`–`06`, `BR-PROV-01` | `sync_runs`, `sync_conflicts`, `providers`, `branches`, `products`, `products_fts`, `product_price_history` | `POST/GET /sync/runs*`, `GET /sync/runs/{id}/conflicts`, `POST /maintenance/price-history-cleanup` | `synchronization-design.md`, `provider-adapter-design.md`, `sqlite-strategy.md`, `ADR-001`, `ADR-004`, `ADR-005`, `ADR-009`, `ADR-011` | `AC-A`, `AC-B`, `AC-C`, `AC-D`, `AC-E`, `AC-H`, `AC-J` | `T-SYNC-01`–`07` |

**Coverage Validation:** 7/7 `BD`, 13/13 `OQ` (12 V1.0 + 1 explicitly deferred V1.1), 81/81 `FR`, 52/52 `BR`, 10/10 `AC` mapped and cross-checked against physical tables and `/api/v1` endpoints.
