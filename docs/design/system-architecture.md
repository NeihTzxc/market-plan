# System Architecture Design – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Baseline:** Requirements Baseline v1.1 ([docs/requirements/baseline.md](../requirements/baseline.md))  
**Status:** Proposed Technical Architecture (Aligned with Phase 01 Modular Monolith & Approved `BD-01`–`BD-07`)

---

## 1. Architectural Overview

MarketPlan is designed as a **lightweight Modular Monolith** inside a single monorepo, running as a single FastAPI backend process backed by a single SQLite database (WAL + FTS5) and a static Vue 3 PWA frontend served behind Nginx.

This design deliberately avoids microservices, distributed caches, message brokers, generic repository layers, dependency injection containers, and enterprise indirection. Every domain module exposes cohesive application services that operate directly on SQLAlchemy 2 sessions and explicit domain rules.

### High-Level Deployment & Trust Boundaries

```mermaid
flowchart LR
    subgraph TrustedNetwork["Trusted Personal Network (localhost / LAN / VPN / Reverse-Proxy Auth - BD-02, NFR-13)"]
        User["Personal User\n(Desktop / Mobile Browser PWA)"]
        Nginx["Nginx Reverse Proxy\n(Static PWA + /api/v1 Proxy)"]
        subgraph Backend["FastAPI Modular Monolith (Single Process)"]
            API["API Layer (/api/v1 Routers + Pydantic v2)"]
            Services["Application Services & Domain Rules"]
            Search["FTS5 Search & Query Composer"]
            Sync["Manual Sync Orchestrator\n(Auth Guard + Single-Flight Lock)"]
            Persist["SQLAlchemy 2 Persistence Layer"]
            Adapter["Provider Adapter\n(GO! Vietnam / Fixture Provider)"]
        end
        SQLite[("SQLite DB\n(WAL + FTS5)\n./data/marketplan.db")]
    end

    subgraph UntrustedExternal["External Untrusted Boundary (Disabled until OQ-13)"]
        GO["GO! Vietnam Public Feeds\nsieuthi-go.vn\n(XML / JSON)"]
    end

    User --> Nginx
    Nginx --> API
    API --> Services
    Services --> Search
    Services --> Sync
    Services --> Persist
    Search --> Persist
    Sync --> Adapter
    Sync --> Persist
    Persist --> SQLite
    Adapter -. "HTTPX (Gated by OQ-13)" .-> GO
```

---

## 2. Backend Module Layout & Responsibilities

Aligned with the existing repository layout (`backend/app/`):

```text
backend/app/
├── core/                  # Pydantic Settings, logging, error types, time/rounding utilities
├── database/              # SQLAlchemy 2 Base, engine, PRAGMA hooks, session factory, FTS helpers
├── providers/             # External retailer isolation (Provider Adapter Pattern)
│   ├── base.py            # SupermarketProvider protocol & canonical DTOs
│   ├── fixtures/          # Fixture-based provider for offline dev & testing (OQ-13)
│   └── go_market/         # GO! Vietnam HTTPX client, XML/JSON parsers (disabled until OQ-13)
└── modules/               # Cohesive vertical domain modules
    ├── dashboard/         # Read-only aggregation for SCR-01
    ├── providers/         # Provider & branch read queries (FR-02-*)
    ├── categories/        # Taxonomy tree, cycle validation, source mappings, manual override/reset
    ├── catalog/           # Products, deterministic normalization, unit price calculation, FTS5 search
    ├── pricing/           # Reference price resolution, manual branch overrides, 12m price history
    ├── shopping/          # Shopping lists, fixed-point items, cost totals, explicit price refresh
    ├── sync/              # Manual sync orchestrator, single-flight lock, conflict resolution, cleanup
    └── settings/          # Single-row personal preferences (default branch, image display toggle)
```

> **Note on `backend/app/workers/`:** Phase 01 created an empty `backend/app/workers/` placeholder anticipating scheduled jobs. Because **`BD-04`** prohibits scheduled synchronization and cron jobs in V1.0, `backend/app/workers/` remains unused in V1.0 (no background scheduler is introduced).

### Layer Responsibilities

| Layer | Responsibility | Prohibited Concerns |
| --- | --- | --- |
| **API Layer** (`router.py`, `schemas.py`) | HTTP routing under `/api/v1`, Pydantic v2 input/output validation, mapping domain errors to HTTP status codes and standard error payloads, session injection via `Depends(get_db)`. | Direct SQL queries, business rule logic, external HTTP calls, provider-specific XML parsing. |
| **Application Services** (`service.py`) | Use-case orchestration, transaction boundaries (`commit` / `rollback`), invoking domain rules, coordinating persistence and FTS5 updates. | HTTP request/response objects, raw FastAPI `HTTPException` leakage, direct HTTPX calls to retailers. |
| **Domain Rules** (`domain.py` / `rules.py`) | Pure deterministic functions: price resolution priority, fixed-point quantity & VND rounding, category cycle detection, packaging/attribute normalization, duplicate conflict reduction, unit-price math, state transitions. | Database I/O, network I/O, global mutable state. |
| **Persistence Layer** (`models.py`, queries) | SQLAlchemy 2 ORM mappings (`Mapped`), constraints, focused query helpers for complex joins/FTS5/aggregations. | Generic `BaseRepository<T>` wrappers with no value; business orchestration. |
| **Provider Adapters** (`app/providers/*`) | Fetching external payloads (or fixtures), validating transport & XML/JSON syntax, converting raw source records into provider-agnostic DTOs (`ProviderProduct`, `ProviderBranch`). | Direct SQLAlchemy DB writes, internal taxonomy assignment, shopping list access. |
| **Normalization & Classification** (`modules/catalog/normalization.py`) | Deterministic pipeline: text normalization, brand cleaning, packaging/volume/weight extraction, dairy attribute extraction, source-category mapping, auto-classification. | Mutating `manual_category_id`, AI/LLM calls, network I/O. |
| **Search Indexing** (`modules/catalog/search.py`) | Vietnamese text folding (`đ/Đ -> d`, diacritic stripping, typo/synonym expansion), FTS5 row upsert/delete/rebuild, safe FTS5 query escaping and relational filter composition. | External search engines (Elasticsearch/Meilisearch). |
| **Sync Orchestration** (`modules/sync/service.py`) | OQ-13 authorization guard, single-flight lock acquisition/release, out-of-transaction fetching, row-order-independent conflict reduction, transactional catalog/history/FTS5 commit, post-sync 12-month retention cleanup. | Holding SQLite write locks during HTTP fetches; destructive deletes on missing/suspicious feeds. |

---

## 3. Module Dependency Boundaries

Dependencies flow strictly downward and avoid circular imports (`NFR-09`):

```mermaid
flowchart TD
    Dashboard["dashboard"] --> Catalog["catalog"]
    Dashboard --> Shopping["shopping"]
    Dashboard --> Sync["sync"]

    Shopping --> Catalog
    Shopping --> Pricing["pricing"]
    Shopping --> ProvidersMod["providers (module)"]

    Sync --> ProviderAdapter["app/providers/* (adapters)"]
    Sync --> ProvidersMod
    Sync --> Categories["categories"]
    Sync --> Catalog
    Sync --> Pricing

    Catalog --> Categories
    Catalog --> Pricing
    Catalog --> ProvidersMod

    Pricing --> ProvidersMod
    Settings["settings"] --> ProvidersMod

    ProvidersMod --> DB["app/database + app/core"]
    Categories --> DB
    Pricing --> DB
    Catalog --> DB
    Shopping --> DB
    Sync --> DB
    Settings --> DB
```

**Enforcement Rules:**
- Core domain modules (`catalog`, `pricing`, `shopping`, `categories`) **never** import `app/providers/go_market/*` (`BR-PROV-03`, `NFR-10`). Only `modules/sync` interacts with the `SupermarketProvider` protocol.
- `shopping` reads catalog products and resolves prices through `pricing` services; `sync` and `catalog` **never** import or mutate `shopping` (`BR-SHOP-06`, `BR-SYNC-09`).
- `categories` has no dependency on `shopping` or `sync`.

---

## 4. Transaction Ownership & Session Lifecycle

1. **Request-Scoped Session:** FastAPI injects one SQLAlchemy `Session` per HTTP request via `get_db()` (`autocommit=False`, `autoflush=False`, `expire_on_commit=False`).
2. **Service-Owned Transactions:** Application services own transaction boundaries. Read endpoints execute queries without calling `commit()`. Write endpoints perform validation, mutate ORM objects, update FTS5 (when product search fields change), and issue a single `session.commit()` (rolling back on any exception).
3. **Sync Short-Write-Transaction Pattern:** Synchronization **never** holds a SQLite write transaction open during external HTTPX requests or XML parsing. It uses discrete short transactions:
   - Tx 1: Acquire lock & insert `sync_runs` (`RUNNING`).
   - *(No DB transaction)*: Fetch external/fixture data, parse XML/JSON, deduplicate, resolve conflicts, normalize in memory.
   - Tx 2: Single atomic transaction upserting branches, products, `product_price_history`, `sync_conflicts`, `products_fts`, and updating `sync_runs` outcome.
   - Tx 3 *(Isolated)*: Opportunistic 12-month `product_price_history` retention cleanup (failure here is logged on `sync_runs` and never rolls back Tx 2).

---

## 5. Configuration, Error Propagation & Logging Boundaries

### Configuration (`app/core/config.py`)
- All environment-specific settings reside in `Settings(BaseSettings)` loaded from `.env` (never hardcoded).
- Phase 04 adds design-level configuration knobs (not yet implemented):
  - `GO_LIVE_SYNC_AUTHORIZED: bool = False` — hard guard enforcing `OQ-13` (production live sync disabled until authorized).
  - `SYNC_PROVIDER_MODE: Literal["fixture", "live"] = "fixture"` — defaults to sanitized fixtures during development/testing.
  - `SYNC_STALE_LOCK_TIMEOUT_SECONDS: int = 1800` — stale lock recovery threshold after crashes.
  - `SQLITE_BUSY_TIMEOUT_MS: int = 5000` (existing).

### Error Propagation
- Domain rules and services raise typed domain exceptions (e.g., `DomainError(code="INVALID_QUANTITY", http_status=422, message=..., details=...)`) defined in `app/core/errors.py`.
- A centralized FastAPI exception handler translates `DomainError` and Pydantic `RequestValidationError` into the unified error response schema defined in [api-contract.md](./api-contract.md).
- Provider adapters raise typed `ProviderError` subclasses (`ProviderTransportError`, `ProviderInvalidDataError`, `ProviderUnauthorizedAccessError`) that `modules/sync` catches, logs to `sync_runs`, and never leaks as raw stack traces.

### Logging Responsibilities
- Structured key-value logging via Python stdlib `logging` (`app/core/logging.py`).
- Log sync lifecycle transitions, anomaly warnings (`SUSPICIOUS_COUNT`), conflict counts, retention cleanup counts, and unexpected 5xx exceptions.
- Never log secrets, raw full 23 MB XML payloads, or user-sensitive network credentials.

---

## 6. External Data Trust Boundaries

All data arriving from external supermarket providers (`sieuthi-go.vn`) is treated as **untrusted external input**:
1. **Transport Guard:** Enforce strict timeouts, response size caps, conservative request spacing, and immediate abort on HTTP `401`, `403`, or `429` (`BR-SYNC-11`).
2. **XML Safety:** Use Python stdlib `xml.etree.ElementTree` with safe parsing (no external entity expansion; `ElementTree` does not resolve external DTD entities by default, and input is scanned/rejected if `<!DOCTYPE` or `<!ENTITY` is present).
3. **URL Sanitization:** Validate `g:link` and `g:image_link` schemes strictly to `https://` before persistence to prevent `javascript:` or non-HTTP injection in the frontend.
4. **Data Quality Isolation:** Synthetic `g:quantity` values from `local-inventory.xml` are discarded at the adapter boundary; duplicate conflicts and 80% count drops never trigger destructive catalog deletes (`OQ-03`, `OQ-04`).
