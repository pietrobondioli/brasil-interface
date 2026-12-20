# Tools unit: codegen, conformance runner, fuzzer, contract interpreter, replay server.
# Run from the repo root: nix develop .#tools -c make ci UNIT=tools
SHELL := bash
.SHELLFLAGS := -euo pipefail -c
ROOT := $(abspath ..)
# Coverage counts pytest plus the real runs (codegen over spec/, the contract check over every case).
COVERAGE_FILE ?= $(ROOT)/tools/.coverage
COV := COVERAGE_FILE=$(COVERAGE_FILE) python3 -E -s -m coverage
COV_RUN := $(COV) run -p --branch --source=tools
COVER_MIN := 100

fmt: ## ruff format check
	cd $(ROOT) && ruff format --check tools

lint: ## ruff ALL and pyright strict
	cd $(ROOT) && ruff check tools
	cd $(ROOT) && pyright tools

test: ## pytest, codegen and the contract check, under branch coverage
	rm -f $(COVERAGE_FILE) $(COVERAGE_FILE).*
	cd $(ROOT) && $(COV_RUN) -m pytest -q -p no:cacheprovider tools
	cd $(ROOT) && $(COV_RUN) -m tools.codegen.main
	cd $(ROOT) && $(COV_RUN) -m tools.contract.check >/dev/null
	$(COV) combine -q
	$(COV) report --show-missing --skip-covered --fail-under=$(COVER_MIN)

conformance: ## Every unit's conformance run exercises the runner and the fuzzer
	@echo "tools: exercised by every unit's conformance"

ci: fmt lint test conformance

.PHONY: fmt lint test conformance ci
