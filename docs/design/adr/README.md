# Architecture Decision Records (ADR) – MarketPlan V1.0

**Baseline Version:** 1.2 (All 11 ADRs Accepted by Product Owner)

All Phase 04 Architecture Decision Records (`ADR-001`–`ADR-011`) have been formally **Accepted** following Product Owner approval of `TQ-01`–`TQ-16`.

| ID | Title | Status | Related Requirements |
| --- | --- | --- | --- |
| [ADR-001](./ADR-001-sqlite-persistence-and-transactions.md) | SQLite Persistence, WAL Transactions & Single-Flight Lock | **Accepted** | `NFR-01`, `NFR-04`, `NFR-08`, `BR-SYNC-03`, `TQ-11`, `TQ-12` |
| [ADR-002](./ADR-002-product-attribute-storage.md) | Minimal Hybrid Product Attribute Storage (Typed Columns + Nullable JSON) | **Accepted** | `FR-03-07`, `FR-03-08`, `FR-05-06`–`08`, `FR-05-14`, `TQ-01` |
| [ADR-003](./ADR-003-category-hierarchy-and-manual-classification.md) | Self-Referencing Category Hierarchy & Independent Auto/Manual Classification | **Accepted** | `BD-03`, `OQ-01`, `OQ-02`, `FR-04-01`, `FR-04-04` |
| [ADR-004](./ADR-004-duplicate-conflict-resolution.md) | Row-Order-Independent Duplicate Conflict Resolution & Logging | **Accepted** | `OQ-03`, `FR-08-06`, `BR-SYNC-13` |
| [ADR-005](./ADR-005-feed-completeness-assessment.md) | Separation of Execution Status, Feed Quality (`< 80%` Non-Destructive Upsert) & `ACTIVE`/`INACTIVE` Lifecycle | **Accepted** | `OQ-04`, `TQ-07`, `TQ-13`, `BR-SYNC-06`, `BR-SYNC-12` |
| [ADR-006](./ADR-006-fixed-point-quantity-and-rounding.md) | Fixed-Point Quantity API Serialization & Deterministic `ROUND_HALF_UP` VND Rounding | **Accepted** | `OQ-07`, `TQ-04`, `TQ-05`, `TQ-06`, `BR-SHOP-12` |
| [ADR-007](./ADR-007-price-history-retention-mechanism.md) | Opportunistic 12-Calendar-Month Reference Price History Retention Cleanup | **Accepted** | `BD-04`, `BD-05`, `OQ-06`, `TQ-02`, `TQ-03`, `BR-PRICE-11` |
| [ADR-008](./ADR-008-sqlite-fts5-vietnamese-search.md) | Content-Storing SQLite FTS5 with Service-Managed Sync & Vietnamese Folding (`đ -> d`) | **Accepted** | `FR-05-01`–`03`, `BR-SEARCH-03`, `TQ-14`, `AC-A`, `NFR-03` |
| [ADR-009](./ADR-009-manual-sync-execution-model.md) | In-Process Async Manual Synchronization (`202 Accepted` + Startup Recovery) | **Accepted** | `BD-04`, `TQ-11`, `TQ-12`, `FR-08-01`, `FR-08-09` |
| [ADR-010](./ADR-010-shopping-list-price-snapshots.md) | Shopping List Dynamic Totals, `DRAFT`-Only Branch Change & Recalculate-and-Compare Refresh | **Accepted** | `OQ-10`, `TQ-08`, `TQ-09`, `TQ-10`, `FR-07-08`, `FR-07-14` |
| [ADR-011](./ADR-011-source-data-authorization-guard.md) | Source Data Usage Authorization Guard & Fixture-First Provider Mode | **Accepted** | `OQ-13`, `BLK-01`, `FR-03-03`, `FR-08-01`, `BR-SYNC-11` |
