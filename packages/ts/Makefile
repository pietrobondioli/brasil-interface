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
	$(BIN)/biome lint --error-on-warnings .
	$(BIN)/tsc --noEmit -p tsconfig.json

test: ## Vitest: unit tests plus every conformance case in process, 100% coverage on src/ (vitest.config.ts)
	$(BIN)/vitest run

build: ## Compile src/ to dist/
	npm run build

conformance: build ## Shared runner (every case), then fresh-oracle fuzz
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

mutation: ## Stryker over src/ (nightly); writes mutation.json {"killed", "total"} for the ratchet
	$(BIN)/stryker run
	jq '[.files[].mutants[] | select(.status != "Ignored" and .status != "CompileError")] | {killed: map(select(.status == "Killed" or .status == "Timeout")) | length, total: length}' reports/mutation/mutation.json > mutation.json

ci: install fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help install fmt lint test build conformance mutation ci
