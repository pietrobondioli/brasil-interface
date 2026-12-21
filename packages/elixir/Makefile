# Unit elixir (brasil_interface, Mix project). From the repo root: nix develop .#elixir -c make ci UNIT=elixir
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Fetch exact dependencies from mix.lock (Hex and rebar bootstrap if missing)
	mix local.hex --force --if-missing
	mix local.rebar --force --if-missing
	mix deps.get

fmt: ## mix format check (writes nothing)
	mix format --check-formatted

lint: ## Compile with warnings as errors, then Credo strict, then Dialyzer
	mix compile --force --warnings-as-errors
	mix credo --strict
	mix dialyzer

test: ## ExUnit unit tests, 100% line coverage of lib/ (mix.exs test_coverage)
	mix test --cover

conformance: ## Shared runner (every case), then fresh-oracle fuzz
	mix compile
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

ci: install fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help install fmt lint test conformance ci
