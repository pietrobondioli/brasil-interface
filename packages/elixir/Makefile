# Unit elixir (brasil_interface, and brasil_interface_apis in apis/). From the repo root: nix develop .#elixir -c make ci UNIT=elixir
# No mutation target yet: the nightly mutation run does not cover this unit.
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

docs: ## ExDoc HTML build with warnings as errors (ex_doc is dev only)
	for p in $(PROJECTS); do (cd $$p && mix docs --warnings-as-errors) || exit 1; done

test: ## ExUnit unit tests, 100% line coverage of lib/ (mix.exs test_coverage)
	@# mix test exits 0 when a project has no test file, so the count it prints must be above 0.
	mkdir -p cover
	for p in $(PROJECTS); do \
	  (cd $$p && mix test --cover) 2>&1 | tee cover/test.log || exit 1; \
	  grep -qE '(^|[ ,])[1-9][0-9]* tests?, ' cover/test.log || { echo "no test ran in $$p"; exit 1; }; \
	done

conformance: ## Shared runner (every case of each package), then fresh-oracle fuzz
	for p in $(PROJECTS); do (cd $$p && mix compile) || exit 1; done
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

pack: ## Build both Hex packages; fail if a runner or test module would ship (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; mix hex.build --output "$$tmp/core.tar" && (cd apis && mix hex.build --output "$$tmp/apis.tar") && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp"/*.tar

ci: install fmt lint docs test conformance pack ## Everything CI runs for this unit

.PHONY: help pack install fmt lint docs test conformance ci
