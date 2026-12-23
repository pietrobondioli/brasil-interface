# Unit python (brasil-interface, uv project). From the repo root:
#   nix develop .#python -c make ci UNIT=python
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install exact dependencies from uv.lock, core and apis
	uv sync --locked
	cd apis && uv sync --locked

fmt: ## Ruff format check (writes nothing), core and apis
	ruff format --check --extend-exclude apis .
	cd apis && ruff format --check .

lint: ## Ruff check (strict, no ignores), then pyright strict, core and apis
	ruff check --extend-exclude apis .
	pyright
	cd apis && ruff check . && pyright

tls-cert: ## Throwaway certificate for the HTTPS tests, made by openssl into apis/build/tls (run before test)
	mkdir -p apis/build/tls
	openssl req -x509 -newkey rsa:2048 -nodes -keyout apis/build/tls/key.pem -out apis/build/tls/cert.pem -days 1 -subj /CN=127.0.0.1 -addext subjectAltName=IP:127.0.0.1

test: tls-cert ## Unit tests and every conformance case in process, 100% line and branch coverage on src/, core and apis
	uv run --locked coverage run -m pytest -q
	uv run --locked coverage report
	cd apis && uv run --locked coverage run -m pytest -q
	cd apis && uv run --locked coverage report

mutation: tls-cert ## mutmut over src/ of core and apis (nightly); writes mutation.json {"killed", "total"} summed over both for the ratchet
	uv run --locked mutmut run
	uv run --locked mutmut export-cicd-stats
	cd apis && uv run --locked mutmut run
	cd apis && uv run --locked mutmut export-cicd-stats
	jq -s '{killed: map(.killed + .timeout) | add, total: map(.total - .skipped) | add}' mutants/mutmut-cicd-stats.json apis/mutants/mutmut-cicd-stats.json > mutation.json

conformance: ## Shared runner (every case) for core and apis, then fresh-oracle fuzz of core
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

ty: ## ty over core and apis, a quick check while editing, not the gate (pyright is)
	ty check src
	cd apis && ty check src

pack: ## Build wheel and sdist of both packages; fail if a runner or test module would ship (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; uv build --quiet --out-dir "$$tmp" && (cd apis && uv build --quiet --out-dir "$$tmp") && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp"/*.whl "$$tmp"/*.tar.gz

ci: install fmt lint test conformance pack ## Everything CI runs for this unit

.PHONY: help pack install fmt lint tls-cert test mutation conformance ty ci
