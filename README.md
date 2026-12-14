# MarketPlan

Personal Supermarket Shopping Planner designed to help discover supermarket products, filter by detailed attributes, compare prices, organize shopping lists, and estimate shopping expenses before visiting physical supermarkets.

## Project Overview

MarketPlan is a personal-use web application (PWA) built as a modular monolith in a single monorepo. The initial supermarket data provider will be **GO! Vietnam**, with a provider-extensible architecture prepared for additional Vietnamese supermarkets such as Bách Hóa Xanh, Lotte Mart, and WinMart.

MarketPlan is **not** an e-commerce platform: online ordering, payment processing, and delivery management are explicitly out of scope.

## Project Objectives

- Maintain a simple, maintainable codebase optimized for rapid personal development and minimal infrastructure cost.
- Normalize product catalog data across supermarket providers for attribute-level filtering and price comparison.
- Provide a clean, mobile-first Progressive Web App experience for pre-trip shopping list and estimated cost planning (online-backed in V1.0; offline support deferred to V1.1).

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Architecture** | Modular Monolith, Monorepo, REST API (`/api/v1`), Responsive PWA |
| **Backend** | Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2.x, Alembic, Pydantic v2, Pydantic Settings, SQLite (WAL + FTS5-ready), HTTPX, uv, Ruff, Pytest |
| **Frontend** | Vue 3 (`<script setup>`), TypeScript, Vite, Vue Router, Pinia, Vuestic UI, Axios, `vite-plugin-pwa`, pnpm, ESLint, Prettier, Vitest |
| **Infrastructure** | Docker, Docker Compose, Nginx, Makefile, Git, GitLab CI/CD |

See [docs/technology-stack.md](docs/technology-stack.md) and [docs/architecture.md](docs/architecture.md) for full details and design rationale.

## Prerequisites

For **local development**:

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Node.js 22+
- [pnpm](https://pnpm.io/) (v12.x)
- GNU Make

For **Docker development**:

- Docker Engine
- Docker Compose v2

## Local Development Setup

1. Install dependencies and initialize `.env`:

   ```bash
   make setup
   ```

2. Run database migrations (verifies Alembic setup):

   ```bash
   make migrate
   ```

3. Start the backend and frontend development servers concurrently with hot reload:

   ```bash
   make dev
   ```

   Or start them individually in separate terminals:

   ```bash
   # Backend (http://localhost:8000)
   cd backend && uv run uvicorn app.main:app --reload

   # Frontend (http://localhost:5173)
   cd frontend && pnpm dev
   ```

## Docker Development Setup

### Production-like stack (static frontend served by Nginx + reverse proxy)

```bash
make build
make up
make ps
```

The application is served through Nginx at `http://localhost:8080` (configurable via `NGINX_PORT`).

### Development stack with hot reload

```bash
make up-dev
```

This runs FastAPI with `--reload` and the Vite development server behind Nginx with WebSocket HMR proxying.

Stop containers cleanly without removing persistent SQLite data:

```bash
make down
```

## Environment Configuration

Copy `.env.example` to `.env` (handled automatically by `make setup`) and customize values as needed:

| Variable | Default | Description |
| --- | --- | --- |
| `APP_NAME` | `MarketPlan` | Human-readable application name |
| `APP_VERSION` | `0.1.0` | Application version reported by API and OpenAPI |
| `APP_ENV` | `development` | Runtime environment (`development`, `production`) |
| `APP_DEBUG` | `true` | FastAPI debug mode |
| `BACKEND_HOST` | `0.0.0.0` | Backend bind address |
| `BACKEND_PORT` | `8000` | Exposed backend port |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed CORS origins |
| `DATABASE_URL` | `sqlite:///./data/marketplan.db` | SQLAlchemy database URL (resolved from repo root locally; Docker mounts `./data` to `/data`) |
| `FRONTEND_PORT` | `5173` | Frontend dev server port |
| `NGINX_PORT` | `8080` | Exposed Nginx reverse proxy port |
| `VITE_API_BASE_URL` | `/api/v1` | API base URL used by Axios in the frontend |
| `LOG_LEVEL` | `INFO` | Standard Python log level |

Never commit `.env` files or SQLite database files (`data/*.db*`).

## Makefile Commands

Run `make help` to view all targets and whether each runs `[local]` or `[docker]`:

| Command | Context | Description |
| --- | --- | --- |
| `make help` | local | List all available commands |
| `make setup` | local | Copy `.env.example` if missing and install backend (`uv`) + frontend (`pnpm`) dependencies |
| `make dev` | local | Run FastAPI (`--reload`) and Vite dev server concurrently |
| `make migrate` | local | Run `alembic upgrade head` |
| `make seed` | local | Run idempotent initial reference data seed (provider, taxonomy, source mappings, settings) |
| `make test` | local | Run Pytest (backend) and Vitest (frontend) |
| `make lint` | local | Run Ruff, ESLint, Prettier check, and `vue-tsc` type check |
| `make format` | local | Format backend (Ruff) and frontend (Prettier) source code |
| `make build` | docker | Build Docker images for all services |
| `make up` | docker | Start production-like Docker Compose stack in detached mode |
| `make up-dev` | docker | Start Docker Compose development stack with hot reload |
| `make down` | docker | Stop and remove containers (preserves `data/` and volumes) |
| `make restart` | docker | Restart running Docker Compose services |
| `make ps` | docker | List running container status |
| `make logs` | docker | Tail Docker Compose service logs |

## API Documentation

When the backend is running:

- **Swagger UI (local):** `http://localhost:8000/docs`
- **ReDoc (local):** `http://localhost:8000/redoc`
- **OpenAPI JSON (local):** `http://localhost:8000/openapi.json`
- **Via Nginx proxy:** `http://localhost:8080/docs`
- **Health endpoint:** `GET /api/v1/health`

## Testing Instructions

Run all automated tests and quality checks locally:

```bash
make test
make lint
```

Or run per workspace:

```bash
# Backend
cd backend && uv run pytest -v
cd backend && uv run ruff check . && uv run ruff format --check .

# Frontend
cd frontend && pnpm test
cd frontend && pnpm lint && pnpm format:check && pnpm type-check
cd frontend && pnpm build
```

## Current Project Status

**Phase 05 — Database Implementation & Provider Foundation**

- Phases 01–04 completed and approved (Project Initialization, GO! Data Source Research, Approved Requirements Baseline v1.1, Approved Technical Design Baseline v1.2).
- SQLAlchemy 2.x relational models (12 tables), Alembic migrations (relational schema + FTS5 virtual table), idempotent seed script, service-managed FTS5 infrastructure, and fixture-based GO! provider foundation (`FixtureGoMarketProvider`).
- Scope strictly follows `BD-01`–`BD-07` (personal use without auth, manual synchronization only, estimated shopping cost only without budget management, GO! Vietnam only in V1.0) and `BLK-01`/`OQ-13` (live GO! production synchronization remains disabled until data usage permission is confirmed).
