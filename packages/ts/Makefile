# Unit ts (@brasil-interface/core). From the repo root: nix develop .#ts -c make ci UNIT=ts
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)
BIN := ./node_modules/.bin

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install exact dependencies from package-lock.json
	npm ci

fmt: ## Biome format check (writes nothing)
	$(BIN)/biome format .

lint: ## Biome lint, then tsc type check (no emit)
	$(BIN)/biome lint .
	$(BIN)/tsc --noEmit -p tsconfig.json

test: ## Vitest unit tests
	$(BIN)/vitest run

build: ## Compile src/ to dist/
	npm run build

conformance: build ## Shared runner (every case), then fresh-oracle fuzz
	python3 -I $(ROOT)/tools/conformance/run.py $(CURDIR)
	python3 -I $(ROOT)/tools/conformance/fuzz.py $(CURDIR) --n 10000

ci: install fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help install fmt lint test build conformance ci
