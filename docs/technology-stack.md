# Technology Stack

This document explains the technologies chosen for MarketPlan and why they fit a personal supermarket shopping planner.

## Backend Stack

| Technology | Role | Why It Fits |
| --- | --- | --- |
| **Python 3.12** | Runtime | Rich data-processing and HTTP/parsing ecosystem, concise syntax, fast iteration speed. |
| **FastAPI** | Web Framework | Type-driven routing, automatic OpenAPI/Swagger generation, Pydantic v2 validation, native async support. |
| **Uvicorn** | ASGI Server | Lightweight, production-ready ASGI server with hot reload in development. |
| **SQLAlchemy 2.x** | ORM & SQL Toolkit | Explicit typed ORM (`Mapped`), fine-grained SQL control, first-class SQLite dialect support. |
| **Alembic** | Database Migrations | Versioned schema evolution with `render_as_batch=True` support for SQLite. |
| **Pydantic v2 & Pydantic Settings** | Validation & Config | Fast schema validation and strongly typed environment-based configuration. |
| **SQLite (+ FTS5)** | Database & Search | Zero-cost embedded relational database with WAL concurrency and built-in FTS5 full-text search. |
| **HTTPX** | HTTP Client | Modern sync/async HTTP client for future supermarket provider integrations and FastAPI testing. |
| **uv** | Dependency Manager | Extremely fast Python environment management with deterministic `uv.lock` lockfiles. |
| **Ruff** | Linter & Formatter | Single fast tool replacing Flake8, isort, and Black. |
| **Pytest** | Test Framework | Clean fixture model and seamless integration with FastAPI's `TestClient`. |

### Why Python and FastAPI Over Rust or Golang?

For MarketPlan's workload, **Python + FastAPI** is deliberately preferred over **Rust** or **Go**:

1. **Workload profile is I/O-bound and data-wrangling heavy, not CPU-bound:** MarketPlan serves a personal user base and periodically fetches, normalizes, and cleans heterogeneous JSON/HTML supermarket catalogs (unit extraction, Vietnamese text normalization, attribute parsing, price deduplication). Execution time is dominated by external network latency and SQLite disk I/O rather than raw CPU throughput.
2. **Faster iteration and lower maintenance cost:** Adapting to changing supermarket APIs or catalog schemas is significantly faster in Python with Pydantic v2 than managing verbose struct mappings in Go or strict lifetime/borrow-checker boilerplate in Rust.
3. **Superior data and parsing ecosystem:** When future phases require HTML parsing (`BeautifulSoup`), text normalization, or optional browser automation (`Playwright`), Python offers mature, first-class libraries with minimal glue code.
4. **Sufficient performance headroom:** FastAPI + Uvicorn + SQLite WAL easily handles hundreds of requests per second on modest hardware — orders of magnitude beyond personal-use needs.

## Frontend Stack

| Technology | Role | Why It Fits |
| --- | --- | --- |
| **Vue 3 (`<script setup>`)** | UI Framework | Approachable Composition API, concise single-file components, strong reactivity model. |
| **TypeScript** | Type System | Catches API contract and UI state bugs early with `vue-tsc` verification. |
| **Vite** | Build Tool | Instant HMR in development and fast optimized production bundles. |
| **Vue Router** | Routing | Standard client-side routing for future catalog, list, and budget views. |
| **Pinia** | State Management | Lightweight, modular, TypeScript-friendly store architecture. |
| **Vuestic UI** | Component Library | Clean, customizable Vue 3 components used selectively (without the admin dashboard template) to build a consumer-friendly shopping UI. |
| **Axios** | HTTP Client | Centralized API configuration, interceptors, and predictable error handling. |
| **vite-plugin-pwa** | PWA Support | Generates the web app manifest and Workbox service worker for mobile installability while keeping `/api/` requests `NetworkOnly`. |
| **pnpm** | Package Manager | Fast, disk-efficient installs with strict dependency resolution and `pnpm-lock.yaml`. |
| **ESLint & Prettier** | Code Quality | Consistent Vue/TypeScript linting and formatting. |
| **Vitest** | Unit Testing | Vite-native test runner with fast execution and `@vue/test-utils` support. |

## Infrastructure & Tooling

| Technology | Role | Why It Fits |
| --- | --- | --- |
| **Docker & Docker Compose** | Containerization | Reproducible local and self-hosted deployments with multi-stage builds and health checks. |
| **Nginx** | Reverse Proxy & Static Server | Serves the production frontend static bundle and routes `/api/` cleanly to FastAPI. |
| **Makefile** | Task Runner | Standardizes local and Docker commands behind memorable targets. |
| **GitLab CI/CD** | Continuous Integration | Automated linting, type checking, testing, and production build verification on every change. |

## Deferred & Excluded Technologies

- **Deferred until needed:** BeautifulSoup, APScheduler, IndexedDB, Playwright (only added when a concrete phase requires them).
- **Explicitly excluded:** Microservices, Kubernetes, PostgreSQL, Redis, Celery, RabbitMQ, Kafka, Elasticsearch, Meilisearch, GraphQL, AI/LLM integrations, vector databases, Flutter.
