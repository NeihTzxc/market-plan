# AGENTS.md — MarketPlan Engineering Guidelines

This file defines mandatory rules and conventions for AI coding agents working on the MarketPlan repository.

## Project Context

MarketPlan is a personal supermarket shopping planner built as a **Modular Monolith** inside a **Monorepo**:

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, SQLite (WAL + FTS5), HTTPX, `uv`, Ruff, Pytest.
- **Frontend:** Vue 3 (`<script setup>`), TypeScript, Vite, Vue Router, Pinia, Vuestic UI (components only — no admin dashboard template), Axios, `vite-plugin-pwa`, `pnpm`, ESLint, Prettier, Vitest.
- **Infrastructure:** Docker, Docker Compose, Nginx, Makefile, GitLab CI/CD.

## Core Principles

1. **Follow the existing architecture and technology stack.**
   - Respect module boundaries (`backend/app/modules/`, `backend/app/providers/`, `backend/app/workers/`, `frontend/src/modules/`).
   - Do not introduce excluded technologies (microservices, Kubernetes, PostgreSQL, Redis, Celery, RabbitMQ, Kafka, Elasticsearch, Meilisearch, GraphQL, AI/LLM integrations, vector databases, Flutter).

2. **Keep solutions simple and maintainable.**
   - Prefer direct, readable code over speculative abstractions.
   - Avoid premature optimization and over-engineering.
   - Do not create empty placeholder classes, unused interfaces, or dead code.

3. **Manage dependencies conservatively.**
   - Do not add new Python or npm dependencies without a clear, verified requirement.
   - Always keep `backend/uv.lock` and `frontend/pnpm-lock.yaml` updated when dependencies change.

4. **Stay strictly within approved scope.**
   - Do not implement unapproved business requirements or speculative features.
   - Do not modify unrelated modules or refactor outside the current task.
   - MarketPlan is not an e-commerce platform (no ordering, payments, or delivery features).

5. **Code quality, language, and typing.**
   - Use **English** for all source code, identifiers, comments, commit messages, and technical documentation.
   - Use explicit Python type annotations and strict TypeScript types.
   - Keep frontend code on Vue 3 Composition API (`<script setup lang="ts">`).
   - Add automated tests (Pytest / Vitest) for all new business logic and bug fixes.

6. **Configuration, security, and data ethics.**
   - Keep secrets, credentials, and environment-specific settings outside source code (use environment variables and `.env`, never commit `.env` or `data/*.db*`).
   - Never bypass supermarket authentication, access controls, rate limits, CAPTCHAs, or anti-bot mechanisms.
   - Do not cache live product price API responses in the PWA service worker by default.

7. **Documentation and safety.**
   - Document important architectural or schema decisions under `docs/`.
   - Never run destructive commands (e.g., deleting SQLite database files, dropping volumes, `git reset --hard`, force pushes) without explicit user approval.
   - Never fabricate command outputs or test results; always run checks and report actual outcomes.

## Standard Verification Commands

Before considering a task complete, run the relevant checks:

```bash
# Backend
cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest -v

# Frontend
cd frontend && pnpm lint && pnpm format:check && pnpm type-check && pnpm test && pnpm build
```
