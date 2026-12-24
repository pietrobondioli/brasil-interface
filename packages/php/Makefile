# Unit php (namespace BrasilInterface). From the repo root: nix develop .#php -c make ci UNIT=php
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := ../..
BIN := ./vendor/bin

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install exact dependencies from composer.lock (core, then apis)
	composer install --no-interaction --no-progress --prefer-dist
	cd apis && composer install --no-interaction --no-progress --prefer-dist

validate: ## composer validate --strict for core and apis
	composer validate --strict
	cd apis && composer validate --strict

fmt: ## PHP-CS-Fixer (PER-CS) check, writes nothing
	$(BIN)/php-cs-fixer check --using-cache=no --diff

lint: ## PHPStan level max
	$(BIN)/phpstan analyse --no-progress --memory-limit=1G

test: ## Every test with no coverage driver, then the covered group under Xdebug path coverage; gates lines and branches at 100%. Tests tagged skip-coverage add no line or branch that the covered group misses; every other test is covered by default
	XDEBUG_MODE=off $(BIN)/phpunit --no-coverage
	php -d memory_limit=-1 bin/covered.php
	php bin/check-coverage.php lines,conditionals

# DIFF_BASE=<ref> (a branch run): mutate only the lines changed since that ref, and write no score.
# SHARD=k/n (k counts from 0; the workflow runs one job per part): mutate only the files of part k of n, see scripts/php_mutation_parts.py.
# Infection refuses a file list together with --git-diff-lines, so a DIFF_BASE run ignores SHARD (the workflow runs it as one job).
# Xdebug: the initial coverage run gets XDEBUG_MODE=coverage from Infection itself (src/Process/OriginalPhpProcess.php);
# the mutant runs are plain processes that inherit XDEBUG_MODE=off from this line (Xdebug loaded, mode off).
mutation: install ## Infection over src/ and apis/src (infection.json5), writes mutation.json as {killed, total}, exit 0 on survivors (needs Xdebug for the coverage run)
	mkdir -p build
	paths=""; if [ -n "$(SHARD)" ] && [ -z "$(DIFF_BASE)" ]; then paths="$$(python3 -I $(ROOT)/scripts/php_mutation_parts.py $(SHARD))"; fi; \
	XDEBUG_MODE=off php -d memory_limit=1G $(BIN)/infection --threads=max --no-progress --only-covering-test-cases --logger-summary-json=build/infection-summary.json --logger-json=build/infection.json $(if $(DIFF_BASE),--git-diff-lines --git-diff-base="$(DIFF_BASE)") -- $$paths
	[ -n "$(DIFF_BASE)" ] || php -r '$$s = json_decode(file_get_contents("build/infection-summary.json"), true)["stats"]; file_put_contents("mutation.json", json_encode(["killed" => $$s["killedCount"] + $$s["timeOutCount"], "total" => $$s["totalMutantsCount"] - $$s["skippedCount"] - $$s["ignoredCount"] - $$s["syntaxErrorCount"]]) . "\n");'

conformance: ## Shared runner (every case of core, then of apis), then fresh-oracle fuzz of core
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

# Packagist ships the GitHub archive of the tag: git archive of the committed tree, minus export-ignore.
pack: ## Archive both packages as Packagist would; fail if a runner or test module would ship (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; git -C $(ROOT) archive --format=tar -o "$$tmp/core.tar" HEAD:packages/php && git -C $(ROOT) archive --format=tar -o "$$tmp/apis.tar" HEAD:packages/php/apis && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp"/*.tar

ci: install validate fmt lint test conformance pack ## Everything CI runs for this unit

.PHONY: help pack install validate fmt lint test mutation conformance ci
