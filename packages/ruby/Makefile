# Unit ruby (brasil_interface gem, Bundler). From the repo root:
#   nix develop .#ruby -c make ci UNIT=ruby
# No mutation target yet: the nightly mutation run does not cover this unit.
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install exact dependencies from Gemfile.lock into vendor/bundle
	bundle config set --local path vendor/bundle
	bundle config set --local frozen true
	bundle install

fmt: ## Standard layout cops (format check, writes nothing)
	bundle exec standardrb --only Layout

lint: ## Standard with the performance cops, Minitest cops, Steep on lib/ and apis/lib (strict, no suppressions), and RBS validation
	bundle exec standardrb
	bundle exec rubocop --only Minitest
	bundle exec steep check
	bundle exec rbs -I sig -I sig-internal -I apis/sig -I apis/sig-internal validate

test: ## Minitest unit tests of both gems and the conformance cases, under 100% line and branch coverage (SimpleCov)
	bundle exec rake test

conformance: ## Shared runner (core and apis cases), then fresh-oracle fuzz
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

pack: ## Build both gems; fail if a runner or test module would ship (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; gem build brasil_interface.gemspec --output "$$tmp/core.gem" && (cd apis && gem build brasil_interface-apis.gemspec --output "$$tmp/apis.gem") && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp"/*.gem

ci: install fmt lint test conformance pack ## Everything CI runs for this unit

.PHONY: help pack install fmt lint test conformance ci
