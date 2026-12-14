# MarketPlan Architecture

## 1. Architectural Style: Modular Monolith

MarketPlan is designed as a **Modular Monolith** inside a single **Monorepo**.

Because this is a personal shopping planner focused on maintainability, low infrastructure cost, and rapid iteration, a single deployable backend process paired with a static Progressive Web App (PWA) frontend avoids the operational overhead of distributed systems while preserving clean internal boundaries.

Key principles:

- **Clear module boundaries:** Business domains (e.g., dashboard, providers, categories, catalog, pricing, shopping lists, manual sync, settings) live as cohesive packages under `backend/app/modules/` and `frontend/src/modules/`. Budget management is explicitly excluded in V1.0 (`BD-06`).
- **Single database, single deployment:** One SQLite database and one FastAPI application keep local development, backups, and self-hosting simple.
- **No premature distribution:** Microservices, message brokers, and external search engines are intentionally omitted unless concrete scaling bottlenecks prove they are needed.

## 2. Monorepo Structure

```text
market-plan/
├── backend/              # Python 3.12 + FastAPI API, database, migrations, providers, workers
│   ├── app/
│   │   ├── core/         # Configuration (Pydantic Settings) and logging
│   │   ├── database/     # SQLAlchemy 2.x Base, engine, session, SQLite PRAGMAs
│   │   ├── modules/      # Domain modules (catalog, categories, pricing, shopping, sync, etc.)
│   │   ├── providers/    # Supermarket provider adapter contracts & fixture-based GO! adapter
│   │   ├── workers/      # Unused in V1.0 (no scheduled synchronization workers per BD-04)
│   │   └── main.py       # FastAPI factory, lifespan, middleware, /api/v1 router
│   ├── migrations/       # Alembic migration scripts
│   └── tests/            # Pytest test suite
├── frontend/             # Vue 3 + TypeScript + Vite + Vuestic UI PWA
│   ├── public/           # Static icons and web manifest assets
│   └── src/
│       ├── components/   # Reusable UI components
│       ├── layouts/      # Mobile-first page shells
│       ├── modules/      # Future feature modules
│       ├── router/       # Vue Router configuration
│       ├── services/     # Axios client and API service functions
│       ├── stores/       # Pinia state stores
│       ├── types/        # Shared TypeScript interfaces
│       └── views/        # Route-level views
├── deploy/nginx/         # Nginx reverse proxy configs (production & dev hot-reload)
├── data/                 # Persistent SQLite database storage (git-ignored .db files)
├── docs/                 # Architecture and technology documentation
├── docker-compose.yml    # Production-like multi-service Compose stack
├── docker-compose.dev.yml# Development hot-reload Compose override
├── Makefile              # Developer workflow entry points
└── .gitlab-ci.yml        # Lint, test, and build CI pipeline
```

## 3. Backend and Frontend Responsibilities

### Backend (`backend/`)

- Exposes versioned REST endpoints under `/api/v1`.
- Owns data persistence, schema migrations (Alembic), validation (Pydantic v2), and domain rules.
- Manages external supermarket data acquisition through isolated provider adapters.
- Configures SQLite integrity and concurrency settings on every connection.

### Frontend (`frontend/`)

- Provides a lightweight, mobile-first consumer web interface using Vue 3 Composition API (`<script setup>`) and Vuestic UI components.
- Communicates exclusively with the backend REST API through a centralized Axios client (`/api/v1`).
- Delivers an installable Progressive Web App shell via `vite-plugin-pwa` (precaching static UI assets while explicitly excluding `/api/*` from service worker caching so product prices are never served stale). V1.0 requires online backend connectivity; offline shopping list and checklist support is deferred to V1.1 (`OQ-11`).

### Reverse Proxy (`deploy/nginx/`)

- Serves as the single HTTP entry point in Docker deployments.
- Routes `/api/*` and OpenAPI routes (`/docs`, `/redoc`, `/openapi.json`) to FastAPI (`backend:8000`) with `Cache-Control: no-store` on API responses.
- Routes `/` to the static Nginx frontend build (`frontend:80`) in production or the Vite dev server (`frontend:5173`, with WebSocket upgrade headers) in Docker development mode.

## 4. Future Supermarket Provider Architecture

To support **GO! Vietnam** first and later onboard **Bách Hóa Xanh**, **Lotte Mart**, and **WinMart** without coupling core domain code to retailer-specific payload formats, each supermarket integration will live under `backend/app/providers/<provider_name>/`.

Planned design:

- **Provider Contract:** A minimal Python protocol/interface defining operations such as fetching categories, fetching product listings, and mapping raw provider payloads into canonical internal product and price DTOs.
- **Isolation:** Provider-specific HTTP headers, pagination, category mappings, and unit normalization stay inside the provider package.
- **Compliance & Respectful Access:** Providers will only use permitted public endpoints or approved data access patterns, respecting rate limits and never bypassing authentication or anti-bot protections.

## 5. SQLite Storage Strategy

SQLite is the primary operational database for MarketPlan:

- **Persistent Storage:** Stored on disk at `./data/marketplan.db` locally and bind-mounted to `/data/marketplan.db` in Docker containers so container rebuilds never lose data.
- **Integrity & Concurrency:** Every SQLite connection enforces:
  - `PRAGMA foreign_keys=ON` for relational integrity.
  - `PRAGMA busy_timeout=5000` to gracefully handle brief write contention during sync jobs.
  - `PRAGMA journal_mode=WAL` (on file-backed databases) to allow concurrent reads while writes occur.
- **Full-Text Search Readiness:** SQLite's built-in **FTS5** extension is verified at test/runtime and will power fast product search in a future phase without introducing an external search cluster.
- **Schema Evolution:** Alembic is configured with `render_as_batch=True` to cleanly handle SQLite table alterations (`ALTER TABLE` limitations).

## 6. Manual Product Synchronization Workflow (`BD-04`)

Catalog and price updates run **exclusively via manual user-initiated synchronization** (`BD-04` — no cron jobs or scheduled background workers in V1.0). Live GO! Vietnam synchronization remains disabled until data usage permission (`OQ-13` / `BLK-01`) is confirmed; development and testing use `FixtureGoMarketProvider`:

1. The user explicitly triggers a manual sync run (`POST /api/v1/sync/runs`, returning `202 Accepted` for in-process background execution per `TQ-11`), guarded by a SQLite partial-unique-index single-flight lock.
2. The provider adapter fetches source data outside write transactions (`FixtureGoMarketProvider` in Phase 05–06; live GO! gated by `BLK-01`).
3. Raw payloads are validated, deduplicated in a row-order-independent manner (`OQ-03`), and normalized deterministically (`TQ-01`).
4. Valid non-conflicting records are upserted into SQLite inside a single atomic transaction (`TQ-13`), recording observed reference price changes (`BD-05`) and updating the content-storing `products_fts` virtual table in the same transaction (`TQ-14`).
5. Opportunistic 12-month price-history retention cleanup runs in a separate isolated transaction (`TQ-02`, `TQ-03`).

## 7. Key Architecture Decisions & Rationale

| Decision | Choice | Rationale |
| --- | --- | --- |
| Application topology | Modular Monolith | Minimal operational complexity, fast refactoring, single deployment unit for personal use. |
| Database | SQLite (WAL + FTS5) | Zero-ops embedded storage, trivial file backups, fast local reads, built-in full-text search. |
| API style | REST (`/api/v1`) | Simple, well-supported by FastAPI/OpenAPI, easy to debug and consume from Vue/Axios. |
| Frontend PWA caching | App shell only; `NetworkOnly` for `/api/` | Enables instant app loading and installability without risking stale supermarket prices. |
| Production frontend hosting | Multi-stage static build on Nginx | Small image footprint, fast static delivery, clean separation from Node.js dev tooling. |
