# MarketPlan V1.0 Requirements Documentation Index

**Phase:** Phase 03 – Business Requirements & Functional Specification (Approved Baseline v1.1)  
**Date:** 2026-12-11  
**Status:** **Approved by Product Owner** (All 7 `BD-01`–`BD-07` and 13 `OQ-01`–`OQ-13` resolutions locked; `OQ-13` remains a production integration blocker)  

This directory contains the official V1.0 requirements specification for **MarketPlan** (Personal Supermarket Shopping Planner), built on the architecture established in Phase 01 ([architecture.md](../architecture.md), [technology-stack.md](../technology-stack.md)) and validated against the empirical GO! Vietnam findings from Phase 02 ([go-market-feasibility-report.md](../research/go-market-feasibility-report.md)).

---

## Document Index

| Document | Scope & Purpose | Key Artifacts |
| --- | --- | --- |
| [baseline.md](./baseline.md) | Approved Requirements Baseline | Baseline version (`1.1`), approved V1.0 scope, deferred V1.1 features, remaining technical questions, production blockers (`OQ-13`) |
| [decision-log.md](./decision-log.md) | Requirements Decision Log | Full audit of `BD-01`–`BD-07` and all 13 approved `OQ-01`–`OQ-13` resolutions vs. original Phase 03 proposals |
| [business-requirements.md](./business-requirements.md) | Business Requirements Document (BRD) | Business problems (`BP-01`–`BP-08`), objectives (`BO-01`–`BO-08`), **7 fixed approved decisions (`BD-01`–`BD-07`)**, Phase 02 constraints, compliance prerequisites, MoSCoW prioritization |
| [functional-specification.md](./functional-specification.md) | Detailed Functional Specification | **81 functional requirements (`FR-01-01`–`FR-08-12`)** across 8 modules, SQLite FTS5 search behavior spec, **10 Given/When/Then acceptance scenarios (`AC-A`–`AC-J`)** |
| [business-rules.md](./business-rules.md) | Business Rules & Domain State Machines | **52 business rules** (`BR-PRICE-*`, `BR-SHOP-*`, `BR-SYNC-*`, `BR-CAT-*`, `BR-PROV-*`, `BR-SEARCH-*`), price resolution priority, shopping list lifecycle (`DRAFT -> SHOPPING -> COMPLETED`), feed quality & conflict rules |
| [product-taxonomy.md](./product-taxonomy.md) | Approved Internal Product Taxonomy | Independent 2-level BHX-inspired Vietnamese grocery taxonomy (`CAT-01`–`CAT-13` + `CAT-00 Chưa phân loại`) with self-referencing `parent_id` for deeper nesting, decoupled from packaging, mapped to all 28 GO! source categories |
| [use-cases.md](./use-cases.md) | Use Cases Specification | **18 end-to-end use cases (`UC-01`–`UC-18`)** for Primary Actor `Personal User` (external provider: `GO! Vietnam`), including flows, exceptions, postconditions, and workflow diagram |
| [screen-specification.md](./screen-specification.md) | Consumer UI Screen Specifications | **8 screens (`SCR-01`–`SCR-08`)** with Vietnamese UI labels, desktop/mobile behavior (V1.0 online-only; offline deferred to V1.1), loading/empty/error states, validation, and acceptance criteria |
| [non-functional-requirements.md](./non-functional-requirements.md) | Non-Functional Requirements | **15 engineering design targets (`NFR-01`–`NFR-15`)** with measurable acceptance conditions (`NFR-07` offline checklist explicitly deferred to V1.1) |
| [requirements-traceability-matrix.md](./requirements-traceability-matrix.md) | Requirements Traceability Matrix (RTM) | Full end-to-end mapping: `BP -> BO -> FR -> BR -> UC -> SCR -> AC` across all 81 functional requirements |
| [open-questions.md](./open-questions.md) | Resolved Open Questions & Assumptions Register | All **13 Phase 03 open questions (`OQ-01`–`OQ-13`) marked Approved**, plus explicit assumptions (`ASM-01`–`ASM-05`) |

---

## Requirement Identifier Conventions

| Prefix | Meaning | Count | Approval Status |
| --- | --- | ---: | --- |
| `BD-XX` | Approved Business Decision | 7 | **Approved (Fixed)** |
| `BP-XX` | Business Problem | 8 | Grounded in Phase 02 |
| `BO-XX` | Business Objective | 8 | Approved |
| `FR-XX-YY` | Functional Requirement (Module `XX`, Item `YY`) | 81 | Approved |
| `BR-<DOM>-XX` | Business Rule (`PRICE`, `SHOP`, `SYNC`, `CAT`, `PROV`, `SEARCH`) | 52 | Approved (`BD-01`–`BD-07` & `OQ-01`–`OQ-13`) |
| `UC-XX` | Use Case | 18 | Approved |
| `SCR-XX` | Screen Specification | 8 | Approved |
| `NFR-XX` | Non-Functional Requirement (Design Target) | 15 | Approved (`NFR-07` offline deferred to V1.1) |
| `AC-X` | Given/When/Then Acceptance Scenario | 10 | Approved |
| `OQ-XX` | Phase 03 Open Question | 13 | **Approved** (`OQ-13` remains production sync blocker) |
| `ASM-XX` | Explicit Assumption | 5 | Documented |

---

## Phase 04 Design Cross-Reference

All Phase 03 requirements are now baselined. Proceed to [baseline.md](./baseline.md), [decision-log.md](./decision-log.md), and the Phase 04 technical design index at [docs/design/README.md](../design/README.md).
