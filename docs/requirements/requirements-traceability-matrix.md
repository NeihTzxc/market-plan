# Requirements Traceability Matrix (RTM) – MarketPlan V1.0

**Document Version:** 1.1 (Approved Requirements Baseline)  
**Phase:** Phase 03 – Business Requirements & Functional Specification  
**Coverage:** 81 / 81 Functional Requirements (`FR-01-01` – `FR-08-12`), 8 Business Problems (`BP-01` – `BP-08`), 8 Business Objectives (`BO-01` – `BO-08`), 52 Business Rules (`BR-*`), 18 Use Cases (`UC-01` – `UC-18`), 8 Screens (`SCR-01` – `SCR-08`), and 10 Acceptance Scenarios (`AC-A` – `AC-J`).  
**Convention:** `N/A` indicates no direct relationship applies. For full Phase 04 design traceability (DB entities, API endpoints, technical design, planned tests), see [docs/design/design-traceability-matrix.md](../design/design-traceability-matrix.md).

---

## Module 01 – Dashboard (`FR-01-*`)

| Business Problem | Business Objective | Functional Req | Priority | Business Rule(s) | Use Case(s) | Screen(s) | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BP-01 | BO-01, BO-07 | **FR-01-01** Display total product count | Must Have | BR-SYNC-06 | UC-01 | SCR-01 | AC-J |
| BP-08 | BO-07 | **FR-01-02** Display last synchronization time | Must Have | BR-SYNC-10 | UC-01 | SCR-01, SCR-07 | AC-E |
| BP-08 | BO-07 | **FR-01-03** Display synchronization status | Must Have | BR-SYNC-03, BR-SYNC-10 | UC-01 | SCR-01, SCR-07 | AC-E |
| BP-06 | BO-06 | **FR-01-04** Display active shopping lists | Must Have | BR-SHOP-01, BR-SHOP-09 | UC-10, UC-13 | SCR-01, SCR-05 | AC-F |
| BP-07 | BO-06 | **FR-01-05** Display estimated shopping cost | Must Have | BR-SHOP-04, BR-SHOP-08, BR-SHOP-10, BR-SHOP-11 | UC-13 | SCR-01, SCR-05, SCR-06 | AC-F, AC-G |
| BP-01 | BO-01 | **FR-01-06** Provide quick access to product categories | Should Have | BR-CAT-01 | UC-02 | SCR-01 | AC-A |
| BP-01, BP-08 | BO-07 | **FR-01-07** Provide a manual synchronization action | Must Have | BR-SYNC-01, BR-SYNC-02, BR-SYNC-03 | UC-01 | SCR-01, SCR-07 | AC-E |

---

## Module 02 – Supermarket Provider (`FR-02-*`)

| Business Problem | Business Objective | Functional Req | Priority | Business Rule(s) | Use Case(s) | Screen(s) | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BP-01 | BO-07, BO-08 | **FR-02-01** Support GO! Vietnam | Must Have | BR-PROV-03, BR-SYNC-11 | UC-01 | SCR-07, SCR-08 | AC-J |
| BP-06, BP-07 | BO-05, BO-06 | **FR-02-02** Display supermarket branches | Must Have | BR-PROV-01 | UC-01, UC-10 | SCR-05, SCR-08 | AC-B |
| BP-06, BP-07 | BO-05, BO-06 | **FR-02-03** Allow selection of intended shopping branch | Must Have | BR-PROV-01, BR-PRICE-03, BR-SHOP-01 | UC-07, UC-10 | SCR-01, SCR-06, SCR-08 | AC-B |
| BP-07 | BO-05 | **FR-02-04** Display product data source | Must Have | BR-PROV-02 | UC-05 | SCR-03, SCR-07, SCR-08 | AC-B |
| BP-07 | BO-05 | **FR-02-05** Display price scope and provenance | Must Have | BR-PROV-01, BR-PROV-02, BR-PRICE-10 | UC-05, UC-07 | SCR-01, SCR-02, SCR-03, SCR-06, SCR-08 | AC-B |
| BP-01 | BO-08 | **FR-02-06** Support future provider extensibility | Must Have | BR-PROV-03 | N/A | SCR-08 | N/A (Architectural: NFR-10) |

---

## Module 03 – Product Catalog (`FR-03-*`)

| Business Problem | Business Objective | Functional Req | Priority | Business Rule(s) | Use Case(s) | Screen(s) | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BP-01 | BO-01, BO-02 | **FR-03-01** Display product listing | Must Have | BR-PRICE-10, BR-PROV-01 | UC-02, UC-03, UC-04, UC-06 | SCR-02 | AC-A, AC-I |
| BP-01, BP-04 | BO-03, BO-05 | **FR-03-02** Display product details | Must Have | BR-CAT-02, BR-PRICE-07, BR-PRICE-10 | UC-05 | SCR-03 | AC-B, AC-D |
| BP-01 | BO-01 | **FR-03-03** Display product images where permitted | Should Have | BR-SYNC-11 | UC-05 | SCR-02, SCR-03, SCR-08 | N/A (Compliance: OQ-13) |
| BP-01, BP-03 | BO-02 | **FR-03-04** Display brand information | Must Have | BR-CAT-01 | UC-03, UC-05 | SCR-02, SCR-03 | AC-A |
| BP-02 | BO-02 | **FR-03-05** Display barcode | Must Have | N/A | UC-03, UC-05 | SCR-03 | N/A (Direct field: `g:gtin`) |
| BP-07 | BO-05 | **FR-03-06** Display reference selling price | Must Have | BR-PRICE-01, BR-PRICE-07, BR-PRICE-10, BR-PROV-01 | UC-05 | SCR-02, SCR-03 | AC-B |
| BP-03, BP-04 | BO-03 | **FR-03-07** Display packaging information | Must Have | BR-CAT-01, BR-CAT-05, BR-PRICE-08 | UC-04, UC-05 | SCR-02, SCR-03 | AC-A |
| BP-03, BP-05 | BO-03, BO-04 | **FR-03-08** Display volume and weight information | Must Have | BR-CAT-05, BR-PRICE-09 | UC-04, UC-05 | SCR-02, SCR-03 | AC-I |
| BP-05 | BO-04 | **FR-03-09** Display normalized unit prices | Must Have | BR-PRICE-01, BR-PRICE-08, BR-PRICE-09 | UC-05, UC-06 | SCR-02, SCR-03 | AC-I |
| BP-01 | BO-05 | **FR-03-10** Provide official product page link | Must Have | BR-PROV-02 | UC-05 | SCR-03 | N/A (Direct link: `g:link`) |
| BP-06 | BO-06 | **FR-03-11** Add products to shopping lists | Must Have | BR-SHOP-02, BR-SHOP-03, BR-SHOP-05 | UC-11 | SCR-02, SCR-03 | AC-C, AC-F |

---

## Module 04 – Category Management (`FR-04-*`)

| Business Problem | Business Objective | Functional Req | Priority | Business Rule(s) | Use Case(s) | Screen(s) | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BP-01 | BO-01 | **FR-04-01** Support hierarchical internal categories | Must Have | BR-CAT-01, BR-CAT-06 | UC-02 | SCR-02, SCR-04 | AC-A |
| BP-01 | BO-01 | **FR-04-02** Map source categories to internal categories | Must Have | BR-CAT-02, BR-CAT-05 | UC-01 | SCR-04 | AC-A |
| BP-01, BP-02 | BO-01, BO-03 | **FR-04-03** Support deterministic rule-based classification | Must Have | BR-CAT-01, BR-CAT-04, BR-CAT-05 | UC-01 | SCR-04, SCR-07 | AC-A |
| BP-01 | BO-01 | **FR-04-04** Support manual product recategorization | Must Have | BR-CAT-03, BR-SYNC-07 | UC-09 | SCR-03, SCR-04 | AC-H |
| BP-01 | BO-01 | **FR-04-05** Support uncategorized products | Must Have | BR-CAT-04 | UC-02, UC-09 | SCR-02, SCR-04 | AC-H |
| BP-01 | BO-01 | **FR-04-06** Support internal category management | Should Have | BR-CAT-01, BR-CAT-04 | UC-09 | SCR-04 | AC-H |
| BP-01 | BO-01, BO-07 | **FR-04-07** Preserve original source category information | Must Have | BR-CAT-02 | UC-01, UC-05, UC-09 | SCR-03, SCR-04 | AC-H |

---

## Module 05 – Search & Advanced Filtering (`FR-05-*`)

| Business Problem | Business Objective | Functional Req | Priority | Business Rule(s) | Use Case(s) | Screen(s) | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BP-02 | BO-02 | **FR-05-01** Search by product name | Must Have | BR-SEARCH-03 | UC-03 | SCR-02 | AC-A |
| BP-02 | BO-02 | **FR-05-02** Support Vietnamese accented and unaccented search | Must Have | BR-SEARCH-03 | UC-03 | SCR-02 | AC-A |
| BP-02 | BO-02 | **FR-05-03** Support multi-keyword search | Must Have | BR-SEARCH-03 | UC-03 | SCR-02 | AC-A |
| BP-02 | BO-02 | **FR-05-04** Search by barcode | Must Have | N/A | UC-03 | SCR-02 | N/A (Direct match: `g:gtin`) |
| BP-01, BP-02 | BO-01, BO-02 | **FR-05-05** Filter by category | Must Have | BR-CAT-01 | UC-02, UC-04 | SCR-02 | AC-A |
| BP-03 | BO-02 | **FR-05-06** Filter by brand | Must Have | BR-SEARCH-01 | UC-04 | SCR-02 | AC-A |
| BP-03, BP-04 | BO-02, BO-03 | **FR-05-07** Filter by packaging type | Must Have | BR-CAT-01, BR-SEARCH-01 | UC-04 | SCR-02 | AC-A |
| BP-03, BP-05 | BO-02, BO-03 | **FR-05-08** Filter by volume and weight | Must Have | BR-SEARCH-01 | UC-04 | SCR-02 | AC-I |
| BP-03, BP-07 | BO-02, BO-05 | **FR-05-09** Filter by price range | Must Have | BR-PRICE-01, BR-PRICE-10 | UC-04 | SCR-02 | AC-B |
| BP-03 | BO-02 | **FR-05-10** Filter by reference availability | Must Have | BR-PROV-01, BR-SYNC-11 | UC-04 | SCR-02 | AC-J |
| BP-05 | BO-04 | **FR-05-11** Sort by selling price | Must Have | BR-PRICE-10 | UC-06 | SCR-02 | AC-I |
| BP-05 | BO-04 | **FR-05-12** Sort by normalized unit price | Must Have | BR-PRICE-09, BR-SEARCH-02 | UC-06 | SCR-02 | AC-I |
| BP-01 | BO-02 | **FR-05-13** Support pagination | Must Have | N/A | UC-02, UC-03, UC-04 | SCR-02 | N/A (Perf: NFR-03) |
| BP-03 | BO-02, BO-03 | **FR-05-14** Support category-specific product attributes | Should Have | BR-CAT-01, BR-CAT-05, BR-SEARCH-01 | UC-02, UC-04 | SCR-02 | AC-A |

---

## Module 06 – Price Management (`FR-06-*`)

| Business Problem | Business Objective | Functional Req | Priority | Business Rule(s) | Use Case(s) | Screen(s) | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BP-07 | BO-05 | **FR-06-01** Display latest reference price | Must Have | BR-PRICE-01, BR-PRICE-07, BR-PRICE-10 | UC-05 | SCR-02, SCR-03 | AC-B |
| BP-07, BP-08 | BO-05 | **FR-06-02** Display price observation timestamp | Must Have | BR-PRICE-05, BR-PRICE-13 | UC-05, UC-08 | SCR-03 | AC-D |
| BP-07 | BO-05 | **FR-06-03** Support manual branch-specific price overrides | Must Have | BR-PRICE-01..04, BR-PRICE-10, BR-PRICE-12 | UC-07 | SCR-03 | AC-B |
| BP-07 | BO-05 | **FR-06-04** Allow removal of manual price overrides | Must Have | BR-PRICE-02, BR-PRICE-10 | UC-07 | SCR-03 | AC-B |
| BP-08 | BO-05 | **FR-06-05** Maintain observed reference price change history | Must Have | BR-PRICE-05, BR-PRICE-06, BR-PRICE-11 | UC-01, UC-08 | SCR-03, SCR-07 | AC-D |
| BP-08 | BO-05 | **FR-06-06** Display price history | Must Have | BR-PRICE-05, BR-PRICE-06, BR-PRICE-11 | UC-05, UC-08 | SCR-03 | AC-D |
| BP-05 | BO-04 | **FR-06-07** Calculate price per individual unit | Must Have | BR-PRICE-01, BR-PRICE-08, BR-PRICE-09 | UC-05, UC-06 | SCR-02, SCR-03 | AC-I |
| BP-05 | BO-04 | **FR-06-08** Calculate price per liter | Must Have | BR-PRICE-01, BR-PRICE-08, BR-PRICE-09 | UC-05, UC-06 | SCR-02, SCR-03 | AC-I |
| BP-05 | BO-04 | **FR-06-09** Calculate price per kilogram | Must Have | BR-PRICE-01, BR-PRICE-08, BR-PRICE-09 | UC-05, UC-06 | SCR-02, SCR-03 | AC-I |
| BP-07 | BO-05 | **FR-06-10** Distinguish reference and manually entered prices | Must Have | BR-PRICE-02, BR-PRICE-10, BR-PROV-01 | UC-05, UC-07 | SCR-02, SCR-03, SCR-06 | AC-B |

---

## Module 07 – Shopping Planner (`FR-07-*`)

| Business Problem | Business Objective | Functional Req | Priority | Business Rule(s) | Use Case(s) | Screen(s) | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BP-06 | BO-06 | **FR-07-01** Create shopping lists | Must Have | BR-SHOP-01, BR-SHOP-10 | UC-10 | SCR-01, SCR-05 | AC-F |
| BP-06 | BO-06 | **FR-07-02** Assign shopping list names | Must Have | N/A | UC-10 | SCR-05, SCR-06 | AC-F |
| BP-06, BP-07 | BO-05, BO-06 | **FR-07-03** Select intended supermarket branch | Must Have | BR-SHOP-01, BR-PROV-01 | UC-10 | SCR-05, SCR-06 | AC-B, AC-F |
| BP-06 | BO-06 | **FR-07-04** Add catalog products | Must Have | BR-SHOP-02, BR-SHOP-03, BR-SHOP-05, BR-SHOP-13, BR-PRICE-10 | UC-11 | SCR-02, SCR-03, SCR-06 | AC-C, AC-F |
| BP-06, BP-07 | BO-06 | **FR-07-05** Update product quantities | Must Have | BR-SHOP-02, BR-SHOP-03, BR-SHOP-04, BR-SHOP-12 | UC-12 | SCR-06 | AC-F |
| BP-06 | BO-06 | **FR-07-06** Remove shopping list items | Must Have | BR-SHOP-04, BR-SHOP-09 | UC-12 | SCR-06 | AC-F |
| BP-07 | BO-06 | **FR-07-07** Adjust individual estimated item prices | Must Have | BR-PRICE-01, BR-PRICE-02, BR-SHOP-04 | UC-12 | SCR-06 | AC-C, AC-F |
| BP-07 | BO-06 | **FR-07-08** Calculate total estimated cost | Must Have | BR-SHOP-04, BR-SHOP-08, BR-SHOP-10, BR-SHOP-11 | UC-11, UC-12, UC-13, UC-18 | SCR-01, SCR-05, SCR-06 | AC-F, AC-G |
| BP-06 | BO-06 | **FR-07-09** Mark products as collected | Must Have | BR-SHOP-08 | UC-15 | SCR-06 | AC-F |
| BP-06 | BO-06 | **FR-07-10** Complete shopping lists | Must Have | BR-SHOP-09, BR-SHOP-14 | UC-16 | SCR-06 | AC-F |
| BP-06 | BO-06 | **FR-07-11** View previous shopping lists | Should Have | BR-SHOP-09 | UC-16, UC-17 | SCR-05, SCR-06 | AC-F |
| BP-06 | BO-06 | **FR-07-12** Duplicate previous shopping lists | Could Have | BR-SHOP-01, BR-SHOP-05, BR-SHOP-09 | UC-17 | SCR-05, SCR-06 | AC-C |
| BP-06, BP-07 | BO-06 | **FR-07-13** Support manually entered items outside catalog | Should Have | BR-SHOP-02, BR-SHOP-04, BR-SHOP-11, BR-SHOP-12 | UC-18 | SCR-06 | AC-G |
| BP-07 | BO-05, BO-06 | **FR-07-14** Explicitly refresh shopping list prices | Must Have | BR-SHOP-06, BR-SHOP-07, BR-PRICE-10 | UC-14 | SCR-06 | AC-C |

---

## Module 08 – Data Synchronization (`FR-08-*`)

| Business Problem | Business Objective | Functional Req | Priority | Business Rule(s) | Use Case(s) | Screen(s) | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BP-01, BP-08 | BO-07 | **FR-08-01** Start synchronization manually | Must Have | BR-SYNC-01, BR-SYNC-02, BR-SYNC-03 | UC-01 | SCR-01, SCR-07 | AC-E |
| BP-06 | BO-07 | **FR-08-02** Synchronize supermarket branches | Must Have | BR-SYNC-04, BR-SYNC-11 | UC-01 | SCR-07, SCR-08 | AC-J |
| BP-01 | BO-07 | **FR-08-03** Synchronize product catalog | Must Have | BR-SYNC-04, BR-SYNC-06, BR-SYNC-11, BR-SYNC-12 | UC-01 | SCR-07 | AC-E, AC-J |
| BP-07, BP-08 | BO-05, BO-07 | **FR-08-04** Synchronize reference prices | Must Have | BR-PRICE-01, BR-PRICE-04, BR-PRICE-07, BR-SYNC-08, BR-SYNC-09 | UC-01 | SCR-07 | AC-B, AC-C, AC-D |
| BP-01 | BO-07 | **FR-08-05** Synchronize reference availability | Must Have | BR-SYNC-11, BR-SYNC-12, BR-PROV-01 | UC-01 | SCR-07 | AC-E, AC-J |
| BP-01 | BO-07 | **FR-08-06** Deduplicate source records | Must Have | BR-SYNC-04, BR-SYNC-13 | UC-01 | SCR-07 | AC-J |
| BP-03, BP-04 | BO-01, BO-03, BO-07 | **FR-08-07** Normalize product information | Must Have | BR-CAT-01..06, BR-SYNC-07 | UC-01 | SCR-07 | AC-A, AC-H |
| BP-08 | BO-05, BO-07 | **FR-08-08** Record price changes | Must Have | BR-PRICE-05, BR-PRICE-06, BR-PRICE-11, BR-SYNC-13 | UC-01 | SCR-03, SCR-07 | AC-D |
| BP-01 | BO-07 | **FR-08-09** Display synchronization progress | Must Have | BR-SYNC-03 | UC-01 | SCR-01, SCR-07 | AC-E |
| BP-01, BP-08 | BO-07 | **FR-08-10** Display synchronization results | Must Have | BR-SYNC-10 | UC-01 | SCR-07 | AC-E, AC-J |
| BP-08 | BO-07 | **FR-08-11** Maintain synchronization history | Should Have | BR-SYNC-10 | UC-01 | SCR-07 | AC-E |
| BP-01 | BO-07 | **FR-08-12** Preserve existing data when synchronization fails | Must Have | BR-SYNC-05, BR-SYNC-06, BR-SYNC-12 | UC-01 | SCR-07 | AC-E |
