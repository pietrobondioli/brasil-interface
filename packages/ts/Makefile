# Unit ts (@brasil-interface/core, and @brasil-interface/apis in apis/). From the repo root: nix develop .#ts -c make ci UNIT=ts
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

# Biome runs its `all` preset. Off in biome.json, and why:
#   noMagicNumbers: weights, moduli and digit positions are the spec's own numbers.
#   noSecrets: flags synthetic document numbers in tests.
#   useImportExtensions: NodeNext needs .js specifiers, the rule wants .ts.
#   noNamespaceImport, noReExportAll, noBarrelFile: the public API is `export * as cpf` namespaces.
#   useExportsLast: exported types come first, and generated pins pair each type with its value.
#   noTernary: style only.
#   The two eval.ts and tests may import Node modules; vitest.config.ts must default-export.
lint: ## Biome lint, then tsc type check (no emit)
	$(BIN)/biome lint --error-on-warnings .
	$(BIN)/tsc --noEmit -p tsconfig.json

test: ## Vitest: unit tests plus every conformance case in process, 100% coverage on both src/ (vitest.config.ts)
	$(BIN)/vitest run

build: ## Compile both packages to their dist/
	npm run build

conformance: build ## Shared runner (every case), then fresh-oracle fuzz
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

mutation: install ## Stryker over src/ (nightly); writes mutation.json {"killed", "total"} for the ratchet
	$(BIN)/stryker run
	jq '[.files[].mutants[] | select(.status != "Ignored" and .status != "CompileError")] | {killed: map(select(.status == "Killed" or .status == "Timeout")) | length, total: length}' reports/mutation/mutation.json > mutation.json

pack: build ## Pack both packages; fail if a runner or test module would ship (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; npm pack --pack-destination "$$tmp" && (cd apis && npm pack --pack-destination "$$tmp") && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp"/*.tgz

ci: install fmt lint test conformance pack ## Everything CI runs for this unit

.PHONY: help pack install fmt lint test build conformance mutation ci
