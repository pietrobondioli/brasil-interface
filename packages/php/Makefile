# Unit php (namespace BrasilInterface). From the repo root: nix develop .#php -c make ci UNIT=php
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := ../..
BIN := ./vendor/bin

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install exact dependencies from composer.lock
	composer install --no-interaction --no-progress --prefer-dist

fmt: ## PHP-CS-Fixer (PER-CS) check, writes nothing
	$(BIN)/php-cs-fixer check --using-cache=no --diff

lint: ## PHPStan level max
	$(BIN)/phpstan analyse --no-progress --memory-limit=1G

test: ## PHPUnit unit tests
	$(BIN)/phpunit

conformance: ## Shared runner (every case), then fresh-oracle fuzz
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

ci: install fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help install fmt lint test conformance ci
