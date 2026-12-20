# Unit dart (package brasil_interface). From the repo root: nix develop .#dart -c make ci UNIT=dart
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)
EVAL := build/eval

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Resolve exact dependencies from pubspec.lock (fails if the lock is stale)
	dart pub get --enforce-lockfile

fmt: ## dart format check (writes nothing)
	dart format --output=none --set-exit-if-changed .

lint: ## dart analyze with infos and warnings fatal
	dart analyze --fatal-infos

test: ## dart test
	dart test

build: ## Compile the eval program to build/eval
	mkdir -p $(dir $(EVAL))
	dart compile exe bin/eval.dart -o $(EVAL)

conformance: build ## Shared runner (every case), then fresh-oracle fuzz
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

ci: install fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help install fmt lint test build conformance ci
