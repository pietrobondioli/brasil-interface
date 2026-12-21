# Unit elixir (brasil_interface, and brasil_interface_apis in apis/). From the repo root: nix develop .#elixir -c make ci UNIT=elixir
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)
# Each Mix project: the core library, then the network clients (apis/ depends on nothing of core).
PROJECTS := . apis

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Fetch exact dependencies from mix.lock (Hex and rebar bootstrap if missing)
	mix local.hex --force --if-missing
	mix local.rebar --force --if-missing
	for p in $(PROJECTS); do (cd $$p && mix deps.get) || exit 1; done

fmt: ## mix format check (writes nothing)
	for p in $(PROJECTS); do (cd $$p && mix format --check-formatted) || exit 1; done

lint: ## Compile with warnings as errors, then Credo strict, then Dialyzer
	for p in $(PROJECTS); do (cd $$p && mix compile --force --warnings-as-errors && mix credo --strict && mix dialyzer) || exit 1; done

test: ## ExUnit unit tests, 100% line coverage of lib/ (mix.exs test_coverage)
	for p in $(PROJECTS); do (cd $$p && mix test --cover) || exit 1; done

conformance: ## Shared runner (every case of each package), then fresh-oracle fuzz
	for p in $(PROJECTS); do (cd $$p && mix compile) || exit 1; done
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

ci: install fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help install fmt lint test conformance ci
