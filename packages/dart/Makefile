# Unit dart: packages brasil_interface (here) and brasil_interface_apis (apis/). From the repo root: nix develop .#dart -c make ci UNIT=dart
# No mutation target yet: the nightly mutation run does not cover this unit.
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)
EVAL := build/eval

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Resolve exact dependencies from both pubspec.lock files (fails if a lock is stale)
	dart pub get --enforce-lockfile
	cd apis && dart pub get --enforce-lockfile

fmt: ## dart format check of both packages (writes nothing)
	dart format --output=none --set-exit-if-changed .

lint: ## dart analyze with infos and warnings fatal, both packages
	dart analyze --fatal-infos --fatal-warnings
	cd apis && dart analyze --fatal-infos --fatal-warnings

doc: install ## dart doc with link validation, both packages (writes the docs to a temporary folder)
	dart doc --validate-links --output $$(mktemp -d) .
	cd apis && dart doc --validate-links --output $$(mktemp -d) .

test: ## dart test, then 100% line coverage of lib/ in both packages (generated files included)
	dart test --coverage=coverage
	dart run coverage:format_coverage --lcov --in=coverage --out=coverage/lcov.info --report-on=lib --packages=.dart_tool/package_config.json
	awk -F: '$$1 == "LF" { f += $$2 } $$1 == "LH" { h += $$2 } END { printf "lib line coverage %d/%d\n", h, f; exit (f == 0 || h != f) }' coverage/lcov.info
	cd apis && dart test --coverage=coverage
	cd apis && dart run coverage:format_coverage --lcov --in=coverage --out=coverage/lcov.info --report-on=lib --packages=.dart_tool/package_config.json
	cd apis && awk -F: '$$1 == "LF" { f += $$2 } $$1 == "LH" { h += $$2 } END { printf "apis lib line coverage %d/%d\n", h, f; exit (f == 0 || h != f) }' coverage/lcov.info

build: ## Compile both eval programs to build/eval
	mkdir -p $(dir $(EVAL))
	dart compile exe bin/eval.dart -o $(EVAL)
	cd apis && mkdir -p build && dart compile exe bin/eval.dart -o build/eval

conformance: build ## Shared runner (every case of both packages), then fresh-oracle fuzz of core
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

# Each package is copied out of the checkout first, as release.yml does: .pubignore hides apis/ from the
# core package and pub applies it to apis/ too, and a copy has no git tree to warn about. Any pub
# warning fails, as it would fail the release.
pack: ## List what pub would publish of both packages; fail if a runner or test module would ship (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; for p in . apis; do d=$$(mktemp -d -p "$$tmp") && cp -R $$p/. $$d && dart pub publish --dry-run -C $$d > $$d.out && python3 -I $(ROOT)/scripts/pack_check.py - < $$d.out || exit 1; done

ci: install fmt lint doc test conformance pack ## Everything CI runs for this unit

.PHONY: help pack install fmt lint doc test build conformance ci
