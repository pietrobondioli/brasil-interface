# Unit php (namespace BrasilInterface). From the repo root: nix develop .#php -c make ci UNIT=php
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := ../..
BIN := ./vendor/bin
# Address-space limit (KiB, ulimit -v) of each PHP process of the coverage and the mutant runs: 3 GiB. Set by the
# recipes below, so a test that sets its own memory_limit still stops. A mutant that hits it fails its test (bin/mutant-limit.php).
MEMORY_KIB := 3145728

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

test: ## Every test with no coverage driver, then the covered group under Xdebug path coverage; gates lines and branches at 100%. Tests tagged skip-coverage (the exhaustive sweeps) run only in the first step: the covered group and Infection leave them out, and their covered form is a smaller test
	mkdir -p build
	XDEBUG_MODE=off $(BIN)/phpunit --no-coverage --log-junit build/all.junit.xml
	ran=$$(grep -o '<testcase ' build/all.junit.xml | wc -l); listed=$$(XDEBUG_MODE=off $(BIN)/phpunit --list-tests | grep -c '^ - '); [ "$$ran" = "$$listed" ] || { echo "test: $$ran tests ran, $$listed are listed" >&2; exit 1; }
	php -d memory_limit=-1 bin/covered.php
	php bin/check-coverage.php lines,conditionals

# DIFF_BASE=<ref> (a branch run): mutate only the lines changed since that ref, and write no score.
# SHARD=k/n (k counts from 0; the workflow runs one job per part): mutate only the files of part k of n, see scripts/php_mutation_parts.py.
# Infection refuses a file list together with --git-diff-lines, so a DIFF_BASE run ignores SHARD (the workflow runs it as one job).
# The coverage is infection-coverage: every covered test (all but skip-coverage) in four shards, not Infection's initial run (the covered tests in one process).
# The mutant runs have no Xdebug (XDEBUG_MODE=off) and the memory limit above; Infection itself runs with
# auto_prepend_file cleared (it refuses that setting), and its test processes load bin/mutant-limit.php from build/mutant-ini. A mutant Infection skips for time is not killed: it stays in the total.
# A run with no mutant fails, so an empty part cannot pass.
mutation: install infection-coverage ## Infection over src/ and apis/src (infection.json5), writes mutation.json as {killed, total}, exit 0 on survivors
	mkdir -p build build/mutant-ini && printf 'auto_prepend_file=%s\n' "$(CURDIR)/bin/mutant-limit.php" > build/mutant-ini/limit.ini
	paths=""; if [ -n "$(SHARD)" ] && [ -z "$(DIFF_BASE)" ]; then paths="$$(python3 -I $(ROOT)/scripts/php_mutation_parts.py $(SHARD))"; fi; \
	ulimit -v $(MEMORY_KIB); \
	XDEBUG_MODE=off PHP_INI_SCAN_DIR="$$(php --ini | sed -n 's/^Scan for additional .ini files in: //p'):$(CURDIR)/build/mutant-ini" php -d auto_prepend_file= -d memory_limit=1G $(BIN)/infection --threads=max --no-progress --only-covering-test-cases --show-mutations=max --skip-initial-tests --coverage=build/infection-coverage --logger-summary-json=build/infection-summary.json --logger-json=build/infection.json $(if $(DIFF_BASE),--git-diff-lines --git-diff-base="$(DIFF_BASE)") -- $$paths
	[ -n "$(DIFF_BASE)" ] || php -r '$$s = json_decode(file_get_contents("build/infection-summary.json"), true)["stats"]; $$total = $$s["totalMutantsCount"] - $$s["ignoredCount"] - $$s["syntaxErrorCount"]; if ($$total === 0) { fwrite(STDERR, "mutation: no mutant in this run\n"); exit(1); } file_put_contents("mutation.json", json_encode(["killed" => $$s["killedCount"] + $$s["timeOutCount"], "total" => $$total]) . "\n");'

# The coverage Infection reads, build/infection-coverage/{coverage-xml,junit.xml}: every covered test, in four shards (bin/covered.php).
infection-coverage: install ## Coverage for Infection: every covered test in four shards, as coverage-xml and junit.xml (needs Xdebug)
	mkdir -p build
	ulimit -v $(MEMORY_KIB); php -d memory_limit=-1 bin/covered.php build/infection-coverage
	python3 -c 'import xml.etree.ElementTree as E; t = sorted(((float(c.get("time", 0)), c.get("class") + "::" + c.get("name")) for c in E.parse("build/infection-coverage/junit.xml").iter("testcase")), reverse=True); print("slowest tests:"); [print(f"  {s:8.2f} s {n}") for s, n in t[:10]]'

conformance: ## Shared runner (every case of core, then of apis), then fresh-oracle fuzz of core
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

# Packagist ships the GitHub archive of the tag: git archive of the committed tree, minus export-ignore.
pack: ## Archive both packages as Packagist would; fail if a runner or test module would ship (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; git -C $(ROOT) archive --format=tar -o "$$tmp/core.tar" HEAD:packages/php && git -C $(ROOT) archive --format=tar -o "$$tmp/apis.tar" HEAD:packages/php/apis && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp"/*.tar

ci: install validate fmt lint test conformance pack ## Everything CI runs for this unit

.PHONY: help pack install validate fmt lint test mutation infection-coverage conformance ci
