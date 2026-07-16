.PHONY: help install dev backend frontend test test-unit test-int lint format typecheck check clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: ## Install Python + Node dependencies
	uv sync --all-extras
	(cd frontend && npm install)

dev: ## Start backend + frontend together
	uv run task dev

backend: ## Start only the backend
	uv run task backend

frontend: ## Start only the frontend
	uv run task frontend

test: ## Run all tests
	uv run task test

test-unit: ## Run unit tests only
	uv run task test_unit

test-int: ## Run integration tests only
	uv run task test_int

test-cov: ## Run all tests with coverage
	uv run task test_cov

lint: ## Run linters
	uv run task lint
	(cd frontend && npm run lint 2>/dev/null || true)

format: ## Run formatters
	uv run ruff format src tests
	(cd frontend && npm run format 2>/dev/null || true)

typecheck: ## Run type checkers
	uv run mypy src tests
	(cd frontend && npm run check 2>/dev/null || true)

check: ## Run everything (CI local)
	uv run task check

clean: ## Remove build artifacts
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage dist build
	rm -rf frontend/.vite frontend/dist frontend/node_modules/.vite
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
