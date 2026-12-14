# MarketPlan V1.0 – Phase 04 Technical Design Index

**Baseline Version:** 1.2 (Phase 04 Approved — All 16 Technical Decisions `TQ-01`–`TQ-16` Resolved)  
**Requirements Baseline:** Approved Baseline v1.1 ([docs/requirements/baseline.md](../requirements/baseline.md))  
**Status:** **Approved Technical Design Baseline** (Phase 05 Database & Provider Foundation in progress; live GO! sync remains blocked by `BLK-01`/`OQ-13`)

---

## Documentation Index

| Document | Scope & Key Contents |
| --- | --- |
| [system-architecture.md](./system-architecture.md) | Modular Monolith layer & module boundaries, dependency graph, transaction ownership, session lifecycle, error propagation, logging, and external trust boundaries |
| [database-design.md](./database-design.md) | Physical SQLite schema (**12 relational tables + 1 FTS5 virtual table**), storage conventions, product attribute strategy, price/history/shopping/sync design, documentation-only reference SQL DDL |
| [data-dictionary.md](./data-dictionary.md) | Full column-level specification (SQLite & SQLAlchemy types, nullability, defaults, PK/FK/UQ/CHECK, delete behavior, requirements, verified example records) |
| [entity-relationship-diagram.md](./entity-relationship-diagram.md) | Complete V1.0 Mermaid ERD + 5 focused domain ERDs (Provider/Catalog, Categories, Pricing, Shopping Planner, Sync/Audit) |
| [sqlite-strategy.md](./sqlite-strategy.md) | SQLite PRAGMAs (`foreign_keys`, `WAL`, `busy_timeout`), `BEGIN IMMEDIATE`, single-writer analysis, DB single-flight sync lock & crash recovery, Docker volume & online backup strategy |
| [index-strategy.md](./index-strategy.md) | 23 explicit unique, composite, and partial indexes with query patterns, write overhead, omitted-index rationale, and `EXPLAIN QUERY PLAN` validation procedure |
| [search-design.md](./search-design.md) | SQLite FTS5 Vietnamese search design (`đ/Đ -> d` Python folding, typo repair, synonyms, safe query escaping, barcode short-circuit, `AC-A` verification matrix) |
| [api-contract.md](./api-contract.md) | Complete `/api/v1` REST API specification (**38 endpoints**: 1 existing `/health` + 37 designed), error code catalog, pagination/sorting/filtering semantics |
| [openapi.yaml](./openapi.yaml) | Machine-readable **OpenAPI 3.1.0** contract draft covering all 38 endpoints and component schemas |
| [provider-adapter-design.md](./provider-adapter-design.md) | `SupermarketProvider` protocol, canonical DTOs, error hierarchy, GO! Vietnam field mapping, and fixture-based development strategy (`OQ-13`) |
| [product-normalization-design.md](./product-normalization-design.md) | 10-stage deterministic normalization & classification pipeline, row-order-independent duplicate conflict reduction (`OQ-03`), verified Phase 02 examples |
| [unit-price-calculation.md](./unit-price-calculation.md) | Canonical `VND/unit`, `VND/L`, `VND/kg` rules, `quantity_scaled` (`scale=1000`) fixed-point math, and deterministic integer `ROUND_HALF_UP` policy (`OQ-07`) |
| [synchronization-design.md](./synchronization-design.md) | Manual sync sequence diagram, 3-transaction boundary model (Tx 1 lock, Tx 2 catalog+FTS5, Tx 3 retention cleanup), 80% anomaly baseline (`OQ-04`), failure matrix |
| [data-lifecycle.md](./data-lifecycle.md) | Entity retention matrix, 12-month reference price history logical vs. physical cleanup semantics (`OQ-06`), backup & recovery implications |
| [migration-plan.md](./migration-plan.md) | Planned Alembic revisions (`0001_initial_domain_schema`, `0002_seed_initial_reference_data`), FK creation order, SQLite batch migration & rollback caveats |
| [testing-strategy.md](./testing-strategy.md) | Pytest & Vitest test plan across DB, Search, Sync, Price History, Shopping Planner, API Contract, and 100k-product performance verification (`NFR-01`–`03`) |
| [design-traceability-matrix.md](./design-traceability-matrix.md) | End-to-end traceability covering 7/7 `BD`, 13/13 `OQ`, 81/81 `FR`, 52/52 `BR`, and 10/10 `AC` |
| [open-questions.md](./open-questions.md) | 16 unresolved technical design questions (`TQ-01`–`TQ-16`), separating 8 implementation-blocking decisions from 8 non-blocking details |
| [adr/README.md](./adr/README.md) | Index of **11 Architecture Decision Records** (`ADR-001`–`ADR-011`) |

---

## Production Integration Blocker Reminder

Per **`OQ-13`** ([docs/requirements/baseline.md](../requirements/baseline.md#7-production-integration-blockers)), live production synchronization against `sieuthi-go.vn` remains **disabled** (`SOURCE_USAGE_NOT_AUTHORIZED`) and remote product image display defaults to **off** until source data usage authorization is confirmed by the Product Owner.
