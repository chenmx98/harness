.PHONY: help install build test lint run clean agent-verify agent-check agent-context

help: ## List all targets with descriptions
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies
	uv sync

build: ## Build the project
	uv build

test: ## Run full test suite
	uv run pytest tests/ -v

lint: ## Run linters + formatters
	uv run ruff check . --fix
	uv run ruff format .

run: ## Start the application
	uv run python -m harness

clean: ## Remove build artifacts
	rm -rf dist/ build/ *.egg-info .pytest_cache __pycache__ .ruff_cache

agent-verify: ## FAST: lint + test (primary agent feedback loop)
	uv run ruff check .
	uv run pytest tests/ -q

agent-check: build lint test ## FULL: build + lint + test (pre-handoff check)

agent-context: ## Print structured project summary for handoffs
	@echo "=== Project: harness ==="
	@echo "Language: Python | Package Manager: uv | Test: pytest"
	@echo "=== Recent Changes ==="
	@git log --oneline -10 2>/dev/null || echo "Not a git repo"
	@echo "=== Test Status ==="
	@uv run pytest tests/ --tb=no -q 2>/dev/null
