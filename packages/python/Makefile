# Unit python (brasil-interface, uv project). From the repo root:
#   nix develop .#python -c make ci UNIT=python
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install exact dependencies from uv.lock
	uv sync --locked

fmt: ## Ruff format check (writes nothing)
	ruff format --check .

lint: ## Ruff check (strict, no ignores), then pyright strict
	ruff check .
	pyright

test: ## Unit tests
	uv run --locked python -m pytest -q

conformance: ## Shared runner (every case), then fresh-oracle fuzz
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

ci: install fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help install fmt lint test conformance ci
