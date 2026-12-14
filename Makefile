SHELL := /usr/bin/env bash
.DEFAULT_GOAL := help

BACKEND_DIR := backend
FRONTEND_DIR := frontend
DOCKER_COMPOSE := docker compose
DOCKER_COMPOSE_DEV := docker compose -f docker-compose.yml -f docker-compose.dev.yml

.PHONY: help setup dev up up-dev down restart build ps logs migrate seed test lint format

help: ## Show available commands (with [local] or [docker] execution context)
	@echo "MarketPlan Development Commands"
	@echo ""
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  make %-12s %s\n", $$1, $$2}'

setup: ## [local] Copy .env.example (if missing) and install backend (uv) and frontend (pnpm) dependencies
	@if [ ! -f .env ]; then cp .env.example .env && echo "Created .env from .env.example"; fi
	cd $(BACKEND_DIR) && uv sync
	cd $(FRONTEND_DIR) && pnpm install

dev: ## [local] Start FastAPI backend and Vite frontend concurrently with hot reload
	@set -e; \
	trap 'kill 0' EXIT INT TERM; \
	(cd $(BACKEND_DIR) && uv run uvicorn app.main:app --host $${BACKEND_HOST:-0.0.0.0} --port $${BACKEND_PORT:-8000} --reload) & \
	(cd $(FRONTEND_DIR) && pnpm dev) & \
	wait

up: ## [docker] Build (if needed) and start the production-like stack (backend, static frontend, nginx)
	$(DOCKER_COMPOSE) up -d

up-dev: ## [docker] Start the Docker development stack with hot reload
	$(DOCKER_COMPOSE_DEV) up -d --build

down: ## [docker] Stop and remove containers without deleting persistent data or volumes
	$(DOCKER_COMPOSE) down

restart: ## [docker] Restart running Docker Compose services
	$(DOCKER_COMPOSE) restart

build: ## [docker] Build Docker images for all services
	$(DOCKER_COMPOSE) build

ps: ## [docker] Show status of Docker Compose services
	$(DOCKER_COMPOSE) ps

logs: ## [docker] Follow logs from Docker Compose services
	$(DOCKER_COMPOSE) logs -f

migrate: ## [local] Apply Alembic database migrations to head
	cd $(BACKEND_DIR) && uv run alembic upgrade head

seed: ## [local] Run idempotent initial reference data seed (provider, taxonomy, mappings, settings)
	cd $(BACKEND_DIR) && uv run python -m app.database.seed

test: ## [local] Run backend (pytest) and frontend (vitest) test suites
	cd $(BACKEND_DIR) && uv run pytest -v
	cd $(FRONTEND_DIR) && pnpm test

lint: ## [local] Run backend (ruff) and frontend (eslint, prettier check, vue-tsc) checks
	cd $(BACKEND_DIR) && uv run ruff check .
	cd $(BACKEND_DIR) && uv run ruff format --check .
	cd $(FRONTEND_DIR) && pnpm lint
	cd $(FRONTEND_DIR) && pnpm format:check
	cd $(FRONTEND_DIR) && pnpm type-check

format: ## [local] Format backend (ruff) and frontend (prettier) source files
	cd $(BACKEND_DIR) && uv run ruff format .
	cd $(FRONTEND_DIR) && pnpm format
